"""Review-driven checks (post hoc, exploratory; see experiments/DEVIATIONS.md D3.7).

1. Negative control: the hierarchy (H) and class (K) features are randomly permuted among elements, so they keep their sparsity but carry no
   information about which mechanism an element belongs to.  LR-H and Proposed are re-run on identical splits (names suffixed '-shuf').
2. Coverage: for isolates that carry an element unseen in training (the novelty flag), how often is the element's most specific hierarchy node
   (gene family or residue site) and its drug class / subclass seen in training?  (mechanistic precondition for the hierarchy features to help)
3. Family recall: under the unseen-allele hold-out, which gene families do the withheld alleles belong to, and what share of resistant carriers
   do Proposed, LR-A, GBT-A and the catalogue rule R1 recover?
"""
import copy, json, pathlib
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from joblib import Parallel, delayed
from ..preprocessing.features import FeatureStore, get_store
from ..preprocessing.hierarchy import Catalog, TAXGROUP
from . import splits as S
from .run_experiments import run_pair

SHUF_SEED = 12345

# ------------------------------------------------------------------ 1. negative control
def _shuf_worker(org, drug, cfg, shuf_dir, ref_dir, rules):
    rows, _ = run_pair(org, drug, cfg, shuf_dir, ref_dir, rules, False)
    for r in rows: r["model"] = r["model"] + "-shuf"
    return rows

def run_negative_control(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); shuf_dir = pathlib.Path(proc_dir).parent / "processed_shufHK"; shuf_dir.mkdir(parents=True, exist_ok=True)
    for org in cfg["organisms"]:
        p = shuf_dir / f"{org}.features.pkl"
        if not p.exists():
            FeatureStore.build(org, proc_dir, ref_dir, shuffle_hk_seed=SHUF_SEED).save(p)
    rules = yaml.safe_load(open(rules_path))
    c2 = copy.deepcopy(cfg); c2["models_main"] = ["LR-H", "Proposed"]; c2["models_ablation"] = []; c2["save_predictions_models"] = []
    c2["splits"].pop("rand", None)
    df = pd.read_csv(out / "raw_results.csv")
    tasks = sorted(df[["org", "drug"]].drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_shuf_worker)(o, d, c2, str(shuf_dir), ref_dir, rules) for o, d in tasks)
    new = pd.DataFrame([r for rr in res for r in rr]); new.to_csv(out / "raw_negctl.csv", index=False)
    log(f"negative control: {len(new)} rows")
    return new

# ------------------------------------------------------------------ shared: split regeneration (no model fitting)
def _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules):
    store = get_store(org, proc_dir, ref_dir)
    idx, y = store.pair(drug); iso = store.iso.iloc[idx]
    years = iso["year"].values.astype(float)
    sp_cfg = cfg["splits"]; toks = set(rules.get(drug, []))
    XA = store.blocks["A"][idx]
    splits = []
    cut = S.temporal_cutoff(years, sp_cfg["temporal"]["target_share"])
    if cut is not None:
        splits += S.temporal_split(y, years, cut, sp_cfg["temporal"]["min_test"], sp_cfg["temporal"]["min_minor"])
    if toks:
        nv = sp_cfg["novel"]
        splits += S.novel_allele_splits(y, XA, store.a_meta, toks, seeds=nv["seeds"], frac=nv["frac"], ctrl_frac=nv["ctrl_frac"],
                                        min_carriers=nv["min_carriers"], max_share=nv["max_share"], min_minor=nv["min_minor"])
    return store, idx, y, splits

def _token_map(store, org, ref_dir):
    """A-column -> (most specific H node, symbol, set of K features) using the same catalogue call as the feature builder."""
    cat = Catalog(ref_dir); tg = TAXGROUP[org]
    hn = {n: i for i, n in enumerate(store.names["H"])}; kn = {n: i for i, n in enumerate(store.names["K"])}
    out = []
    for nm in store.names["A"]:
        tok = nm[2:]; d = cat.describe(tok, tg)
        first = f"H:{d['hier'][0]}" if d["hier"] else None
        pk, pc = ("K", "C") if d["complete"] else ("Kp", "Cp")
        ks = [kn[f"{pk}:{t}"] for t in d["sub"] if f"{pk}:{t}" in kn] + [kn[f"{pc}:{t}"] for t in d["cls"] if f"{pc}:{t}" in kn]
        hs = [hn[f"H:{n}"] for n in d["hier"] if f"H:{n}" in hn]
        out.append(dict(symbol=d["symbol"], first=hn.get(first), hs=hs, ks=ks, family=((d["hier"][-1] if d["is_point"] else d["hier"][0]) if d["hier"] else d["symbol"].split("_")[0])))
    return out

# ------------------------------------------------------------------ 2. coverage of unseen elements
def _coverage_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    tm = _token_map(store, org, ref_dir)
    XA, XH, XK = store.blocks["A"][idx], store.blocks["H"][idx], store.blocks["K"][idx]
    rows = []
    for s_ in splits:
        tr, te = s_["train"], s_["test"]
        cA, cH, cK = (np.asarray(X[tr].sum(0)).ravel() for X in (XA, XH, XK))
        unseen = (cA == 0)
        Xt = XA[te].tocsc()
        n_occ = n_fam = n_hier = n_cls = n_any = 0; n_flag = n_fullcov = 0
        flagged_rows = {}
        for j in np.where(unseen)[0]:
            r = Xt[:, j].nonzero()[0]
            if len(r) == 0: continue
            m = tm[j]
            fam_seen = m["first"] is not None and cH[m["first"]] > 0
            hier_seen = any(cH[h] > 0 for h in m["hs"])
            cls_seen = any(cK[k] > 0 for k in m["ks"])
            for i in r:
                flagged_rows.setdefault(i, []).append((fam_seen, hier_seen, cls_seen))
            n_occ += len(r); n_fam += fam_seen * len(r); n_hier += hier_seen * len(r); n_cls += cls_seen * len(r); n_any += (hier_seen or cls_seen) * len(r)
        n_flag = len(flagged_rows)
        n_full = sum(all(a or c for (a, b_, c) in v) for v in flagged_rows.values())      # every unseen element has a seen family/site or class
        n_full_h = sum(all(b_ or c for (a, b_, c) in v) for v in flagged_rows.values())
        rows.append(dict(org=org, drug=drug, split=s_["split"], split_id=s_["split_id"], n_test=len(te), n_flagged=n_flag, n_occ=n_occ,
                         occ_family_seen=int(n_fam), occ_anyH_seen=int(n_hier), occ_class_seen=int(n_cls), occ_H_or_K_seen=int(n_any),
                         flagged_fully_covered_family_or_class=n_full, flagged_fully_covered_anyH_or_class=n_full_h))
    return rows

def run_coverage(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    tasks = sorted(df.drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_coverage_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    cov = pd.DataFrame([r for rr in res for r in rr]); cov.to_csv(out / "coverage_unseen_by_split.csv", index=False)
    summ = {}
    for sp_, g in cov.groupby("split"):
        tot = g[["n_test", "n_flagged", "n_occ", "occ_family_seen", "occ_anyH_seen", "occ_class_seen", "occ_H_or_K_seen",
                 "flagged_fully_covered_family_or_class", "flagged_fully_covered_anyH_or_class"]].sum()
        summ[sp_] = dict(n_splits=int(len(g)), flagged_share=float(tot.n_flagged / tot.n_test), occ=int(tot.n_occ),
                         family_seen=float(tot.occ_family_seen / tot.n_occ), anyH_seen=float(tot.occ_anyH_seen / tot.n_occ),
                         class_seen=float(tot.occ_class_seen / tot.n_occ), H_or_K_seen=float(tot.occ_H_or_K_seen / tot.n_occ),
                         flagged_fully_covered=float(tot.flagged_fully_covered_family_or_class / tot.n_flagged),
                         flagged_fully_covered_anyH=float(tot.flagged_fully_covered_anyH_or_class / tot.n_flagged))
    json.dump(summ, open(out / "coverage_unseen.json", "w"), indent=1)
    log("coverage: " + json.dumps(summ))
    return summ

# ------------------------------------------------------------------ 3. recall by gene family (NOVEL)
def _family_pair(org, drug, cfg, proc_dir, ref_dir, rules, pred):
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    tm = _token_map(store, org, ref_dir); XA = store.blocks["A"][idx]
    acc = store.iso.target_acc.values[idx]; P = pred[(pred.org == org) & (pred.drug == drug) & (pred.split == "NOVEL")]
    if P.empty: return []
    W = {m: g.set_index(["split_id", "target_acc"])["pred"] for m, g in P.groupby("model")}
    rows = []
    for s_ in splits:
        if s_["split"] != "NOVEL": continue
        te, held = s_["test"], s_["extra"]["held"]; car = s_["extra"]["carrier_mask"]
        Xh = XA[te][:, held].tocsr()
        for r_i in np.where(car & (y[te] == 1))[0]:
            cols = Xh[r_i].nonzero()[1]
            if len(cols) == 0: continue
            j = held[cols[0]]; key = (s_["split_id"], acc[te[r_i]])
            rec = dict(org=org, drug=drug, split_id=s_["split_id"], family=tm[j]["family"], allele=store.names["A"][j][2:])
            for m, ser in W.items(): rec[m] = int(ser.get(key, np.nan)) if key in ser.index else np.nan
            rows.append(rec)
    return rows

def run_family_recall(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path)); pred = pd.read_parquet(out / "predictions.parquet")
    pred = pred[pred.split == "NOVEL"]
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    tasks = sorted(df.drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_family_pair)(o, d, cfg, proc_dir, ref_dir, rules, pred) for o, d in tasks)
    car = pd.DataFrame([r for rr in res for r in rr]); car.to_csv(out / "family_recall_carriers.csv", index=False)
    models = [m for m in ["Proposed", "LR-A", "GBT-A", "R1"] if m in car.columns]
    g = car.groupby("family")
    tab = pd.DataFrame({"n_resistant_carrier_draws": g.size(), "n_pairs": g.apply(lambda x: x[["org", "drug"]].drop_duplicates().shape[0], include_groups=False),
                        "example_alleles": g.apply(lambda x: ", ".join(x.allele.value_counts().index[:3]), include_groups=False)})
    for m in models: tab[f"recall_{m}"] = g[m].mean()
    tab = tab.sort_values("n_resistant_carrier_draws", ascending=False)
    tab.to_csv(out / "family_recall.csv"); log(f"family recall: {len(car)} resistant-carrier draws, {len(tab)} families")
    return tab

# ------------------------------------------------------------------ 4. which elements drive the false resistance calls of the catalogue rule R1?
def _r1fp_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    store = get_store(org, proc_dir, ref_dir); idx, y = store.pair(drug); toks = set(rules.get(drug, []))
    if not toks: return []
    tm = _token_map(store, org, ref_dir); XA = store.blocks["A"][idx].tocsc()
    rule_cols_A = [j for j, (c, sb) in enumerate(zip(store.a_meta["core"], store.a_meta["sub"])) if c and (set(sb) & toks)]
    rows = []
    for j in rule_cols_A:
        r = XA[:, j].nonzero()[0]
        if len(r) == 0: continue
        rows.append(dict(org=org, drug=drug, family=tm[j]["family"], allele=store.names["A"][j][2:], n_carrier=len(r), n_resistant=int(y[r].sum()),
                         n_susceptible=int((1 - y[r]).sum())))
    return rows

def run_r1_false_positive_elements(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    """Descriptive, full-data (no split): for every allele that satisfies the R1 rule for a drug, how many carriers are susceptible?  Aggregated to gene family."""
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    tasks = sorted(df.drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_r1fp_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    al = pd.DataFrame([r for rr in res for r in rr]); al.to_csv(out / "r1_rule_elements_by_allele.csv", index=False)
    fam = al.groupby(["org", "family"]).agg(n_pairs=("drug", "nunique"), carrier_calls=("n_carrier", "sum"), resistant=("n_resistant", "sum"), susceptible=("n_susceptible", "sum")).reset_index()
    fam["ppv"] = fam.resistant / fam.carrier_calls
    fam.to_csv(out / "r1_rule_elements_by_family.csv", index=False)
    log(f"r1 false-positive elements: {len(al)} alleles, {len(fam)} org-family rows"); return fam
