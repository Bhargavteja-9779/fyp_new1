"""Main experiment runner: species-drug pairs x split families x models -> long result table (+ stored predictions)."""
import sys, time, json, pathlib, warnings
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from joblib import Parallel, delayed
from ..preprocessing.features import get_store
from ..models import registry as R
from . import splits as S
from .metrics import compute_metrics, confusion

SUBSETS = ("nov", "car")  # novelty-flag subset (all splits) ; held-out-allele carriers (NOVEL split only)

def load_cfg(path):
    return yaml.safe_load(open(path))

def eligible_pairs(store, inc):
    g = store.lab.groupby("drug").y.agg(n="size", r="sum")
    g["minor"] = np.minimum(g.r, g.n - g.r)
    return sorted(g[(g.n >= inc["min_labeled"]) & (g.minor >= inc["min_minority"])].index)

def _design(store, idx, blocks):
    mats, isal = [], []
    for b in blocks:
        m = store.blocks[b][idx]; mats.append(m); isal.append(np.full(m.shape[1], b == "A"))
    return sp.hstack(mats, format="csr"), np.concatenate(isal)

def _sub(row, prefix, y, pred, mask):
    if mask is None or mask.sum() == 0:
        c = dict(tp=0, fp=0, tn=0, fn=0)
    else:
        c = confusion(y[mask], pred[mask])
    for k, v in c.items(): row[f"{prefix}_{k}"] = v

def run_pair(org, drug, cfg, proc_dir="data/processed", ref_dir="data/reference", rules=None, run_ablation=True):
    warnings.filterwarnings("ignore")
    store = get_store(org, proc_dir, ref_dir)
    idx, y = store.pair(drug)
    iso = store.iso.iloc[idx]
    groups = iso["group"].values; years = iso["year"].values.astype(float); proj = iso["bioproject_acc"].fillna("NA").values
    XA = store.blocks["A"][idx]; XK = store.blocks["K"][idx]; core = store.core_sub[idx]
    toks = set(rules.get(drug, [])) if rules else set()
    rule_cols = [j for j, nme in enumerate(store.core_sub_names) if nme in toks]
    rule_pred_all = (np.asarray(core[:, rule_cols].sum(1)).ravel() > 0) if rule_cols else np.zeros(len(idx), bool)
    # allele-level columns that are complete core elements whose subclass tokens match the drug's a-priori token set (used by R1b only)
    rule_cols_A = [j for j, (c, sb) in enumerate(zip(store.a_meta["core"], store.a_meta["sub"])) if c and (set(sb) & toks)]
    sp_cfg = cfg["splits"]
    all_splits = []
    all_splits += S.rand_splits(y, **sp_cfg["rand"]) if "rand" in sp_cfg else []
    all_splits += S.group_splits(y, groups, **sp_cfg["group"])
    cut = S.temporal_cutoff(years, sp_cfg["temporal"]["target_share"])
    if cut is not None:
        all_splits += S.temporal_split(y, years, cut, sp_cfg["temporal"]["min_test"], sp_cfg["temporal"]["min_minor"])
    if toks:
        nv = sp_cfg["novel"]
        all_splits += S.novel_allele_splits(y, XA, store.a_meta, toks, seeds=nv["seeds"], frac=nv["frac"], ctrl_frac=nv["ctrl_frac"],
                                            min_carriers=nv["min_carriers"], max_share=nv["max_share"], min_minor=nv["min_minor"])
    models_main = cfg["models_main"]; models_abl = cfg.get("models_ablation", []) if run_ablation else []
    rows, preds = [], []
    design_cache = {}
    for sp_ in all_splits:
        tr, te = sp_["train"], sp_["test"]
        names = list(models_main) + ([m for m in models_abl if sp_["split"] in cfg.get("ablation_splits", [])])
        seen_A = np.asarray(XA[tr].sum(0)).ravel() > 0
        flag = np.asarray(XA[te][:, ~seen_A].sum(1)).ravel() > 0 if (~seen_A).any() else np.zeros(len(te), bool)
        car = sp_["extra"].get("carrier_mask")
        for name in names:
            if name in ("R1", "R1b") and not toks: continue
            stochastic = R.is_stochastic(name)
            seeds = cfg["model_seeds_temporal"] if (sp_["split"] == "TEMPORAL" and stochastic) else [0]
            blocks = R.blocks_of(name)
            if blocks and blocks not in design_cache:
                design_cache[blocks] = _design(store, idx, blocks)
            for seed in seeds:
                if blocks:
                    Xf, isal = design_cache[blocks]
                    seen = np.asarray(Xf[tr].sum(0)).ravel() > 0
                    Xtr, Xte, isal = Xf[tr][:, seen], Xf[te][:, seen], isal[seen]
                    nfeat = int(seen.sum())
                else:
                    Xtr = Xte = isal = None; nfeat = 0
                kc = (XK[tr], XK[te]) if name == "R2" else None
                rc = (XA[tr][:, rule_cols_A], XA[te][:, rule_cols_A], y[tr]) if name == "R1b" else None
                prob, pred, tfit, tpred, npar = R.fit_predict(name, Xtr, y[tr], Xte, isal, seed=seed, rule_pred=rule_pred_all[te], kcols=kc, rcols=rc)
                m = compute_metrics(y[te], pred, prob)
                row = dict(org=org, drug=drug, split=sp_["split"], split_id=sp_["split_id"], model=name, seed=seed,
                           n_train=len(tr), n_test=len(te), prev_test=float(y[te].mean()), prev_train=float(y[tr].mean()),
                           n_flag=int(flag.sum()), n_feat=nfeat, fit_s=tfit, pred_s=tpred, n_params=int(npar), **m)
                _sub(row, "nov", y[te], pred, flag)
                _sub(row, "seen", y[te], pred, ~flag)
                if car is not None:
                    _sub(row, "car", y[te], pred, car)
                rows.append(row)
                if name in cfg["save_predictions_models"] and sp_["split"] in cfg["save_predictions_splits"]:
                    preds.append(pd.DataFrame(dict(org=org, drug=drug, split=sp_["split"], split_id=sp_["split_id"], model=name, seed=seed,
                                                   target_acc=store.iso.target_acc.values[idx[te]], y=y[te].astype(np.int8),
                                                   prob=(prob if prob is not None else pred).astype(np.float32), pred=pred.astype(np.int8),
                                                   flag=flag.astype(np.int8))))
    return rows, (pd.concat(preds, ignore_index=True) if preds else None)

def run_all(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rules = yaml.safe_load(open(rules_path))
    tasks = []
    for org in cfg["organisms"]:
        store = get_store(org, proc_dir, ref_dir)
        drugs = eligible_pairs(store, cfg["inclusion"])
        if cfg.get("max_pairs_per_org"): drugs = drugs[: cfg["max_pairs_per_org"]]
        tasks += [(org, d) for d in drugs]
    log(f"{len(tasks)} species-drug pairs")
    t0 = time.time()
    res = Parallel(n_jobs=cfg["n_jobs"], verbose=0)(delayed(run_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    rows = [r for rr, _ in res for r in rr]
    df = pd.DataFrame(rows); df.to_csv(out / "raw_results.csv", index=False)
    pr = [p for _, p in res if p is not None]
    if pr: pd.concat(pr, ignore_index=True).to_parquet(out / "predictions.parquet", index=False)
    log(f"done: {len(df)} result rows in {time.time()-t0:.0f}s")
    return df

def rerun_pairs(cfg, out_dir, pairs, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    """Re-run selected (org, drug) pairs and replace their rows in raw_results.csv / predictions.parquet (see DEVIATIONS.md D3.1)."""
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(run_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in pairs)
    df = pd.read_csv(out / "raw_results.csv"); key = set(pairs)
    keep = df[[ (o, d) not in key for o, d in zip(df.org, df.drug)]]
    new = pd.DataFrame([r for rr, _ in res for r in rr])
    log(f"rerun: removed {len(df)-len(keep)} old rows, added {len(new)} new rows for {len(pairs)} pairs")
    pd.concat([keep, new], ignore_index=True).to_csv(out / "raw_results.csv", index=False)
    pp = out / "predictions.parquet"
    if pp.exists():
        old = pd.read_parquet(pp); old = old[[ (o, d) not in key for o, d in zip(old.org, old.drug)]]
        npred = [p for _, p in res if p is not None]
        pd.concat([old] + npred, ignore_index=True).to_parquet(pp, index=False)


def run_extra(cfg, out_dir, models, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", tag="extra", log=print):
    """Run additional (post-hoc, disclosed) models on exactly the same splits and append them to raw_results.csv / predictions.parquet."""
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    c2 = dict(cfg); c2["models_main"] = list(models); c2["models_ablation"] = []; c2["save_predictions_models"] = [m for m in models if m == "R1b"]  # only the rule baseline needs stored predictions
    df = pd.read_csv(out / "raw_results.csv")
    if set(models) & set(df.model.unique()):
        log("extra models already present; skipping"); return df
    tasks = sorted(df[["org", "drug"]].drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(run_pair)(o, d, c2, proc_dir, ref_dir, rules, False) for o, d in tasks)
    new = pd.DataFrame([r for rr, _ in res for r in rr])
    log(f"extra models {models}: {len(new)} rows")
    pd.concat([df, new], ignore_index=True).to_csv(out / "raw_results.csv", index=False)
    pp = out / "predictions.parquet"; npred = [p for _, p in res if p is not None]
    if pp.exists() and npred: pd.concat([pd.read_parquet(pp)] + npred, ignore_index=True).to_parquet(pp, index=False)
    return new
