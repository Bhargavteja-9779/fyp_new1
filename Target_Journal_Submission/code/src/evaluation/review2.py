"""Exploratory experiments prompted by internal review rounds 3 and 5 (experiments/DEVIATIONS.md D5; post hoc, not part of H1-H5).

E1  Tuned baselines: LR-A-cv, GBT-A-cv, Proposed-cv.  Hyper-parameters are selected inside the training set only (3-fold stratified CV, balanced accuracy)
    on the TEMPORAL and NOVEL splits of the main run.
E2  Whole-family hold-out (NOVELFAM): every allele of a withheld gene family or residue site is removed from training, so the family node of the hierarchy
    has no training occurrence (broader ancestors and the drug class usually remain).
"""
import pathlib, warnings
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.metrics import balanced_accuracy_score
from ..preprocessing.features import get_store
from ..models import learners as L, registry as R
from . import splits as S
from .metrics import compute_metrics, confusion
from .review_checks import _pair_setup, _token_map

C_GRID = (0.1, 0.3, 1.0, 3.0, 10.0)
GBT_GRID = ((7, 100, 0.1, 5), (15, 200, 0.05, 5), (31, 200, 0.05, 5), (15, 400, 0.03, 10))   # leaves, trees, learning rate, min child samples
TUNED = {"LR-A-cv": ("lr", "A"), "GBT-A-cv": ("gbt", "A"), "Proposed-cv": ("masked", "AHK")}
FAM_MODELS = ["R1", "LR-A", "GBT-A", "LR-H", "GBT-MR", "Proposed"]

def _design(store, idx, blocks):
    mats, isal = [], []
    for b in blocks:
        m = store.blocks[b][idx]; mats.append(m); isal.append(np.full(m.shape[1], b == "A"))
    return sp.hstack(mats, format="csr"), np.concatenate(isal)

# ------------------------------------------------------------------ E1: tuned baselines
def _fit_predict_tuned(kind, Xtr, ytr, Xte, isal, seed=0):
    """Return (prob, chosen hyper-parameter) after 3-fold inner CV on the training set."""
    import lightgbm as lgb
    grid = GBT_GRID if kind == "gbt" else C_GRID
    def fit(hp, X, y):
        if kind == "lr": return L.make_lr(hp).fit(X, y)
        if kind == "masked": return L.fit_masked_lr(X, y, isal, p=0.3, K=5, C=hp, seed=seed)
        nl, ne, lr, mc = hp
        return lgb.LGBMClassifier(n_estimators=ne, num_leaves=nl, learning_rate=lr, min_child_samples=mc, subsample=0.9, subsample_freq=1,
                                  colsample_bytree=0.9, class_weight="balanced", n_jobs=1, random_state=seed, verbose=-1).fit(X.astype(np.float32), y)
    def proba(m, X): return m.predict_proba(X.astype(np.float32) if kind == "gbt" else X)[:, 1]
    best, bscore = grid[len(grid) // 2 if kind != "gbt" else 1], -1.0   # fallback: the untuned default (C = 1 / 15 leaves, 200 trees)
    try:
        skf = list(StratifiedKFold(3, shuffle=True, random_state=seed).split(Xtr, ytr))
        for hp in grid:
            sc = np.mean([balanced_accuracy_score(ytr[b], (proba(fit(hp, Xtr[a], ytr[a]), Xtr[b]) >= 0.5).astype(int)) for a, b in skf])
            if sc > bscore + 1e-12: best, bscore = hp, sc
    except ValueError:
        pass
    return proba(fit(best, Xtr, ytr), Xte), best

def _row(org, drug, split, split_id, model, seed, tr, te, y, prob, pred, flag, car=None, **extra):
    m = compute_metrics(y[te], pred, prob)
    row = dict(org=org, drug=drug, split=split, split_id=split_id, model=model, seed=seed, n_train=len(tr), n_test=len(te),
               prev_test=float(y[te].mean()), prev_train=float(y[tr].mean()), n_flag=int(flag.sum()), **m, **extra)
    for pre, mask in (("nov", flag), ("seen", ~flag)) + ((("car", car),) if car is not None else ()):
        c = confusion(y[te][mask], pred[mask]) if mask.sum() else dict(tp=0, fp=0, tn=0, fn=0)
        for k, v in c.items(): row[f"{pre}_{k}"] = v
    return row

def _tuned_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    XA = store.blocks["A"][idx]; cache = {}; rows = []
    for s_ in splits:
        tr, te = s_["train"], s_["test"]
        seen_A = np.asarray(XA[tr].sum(0)).ravel() > 0
        flag = np.asarray(XA[te][:, ~seen_A].sum(1)).ravel() > 0 if (~seen_A).any() else np.zeros(len(te), bool)
        car = s_["extra"].get("carrier_mask")
        for name, (kind, blocks) in TUNED.items():
            if blocks not in cache: cache[blocks] = _design(store, idx, blocks)
            Xf, isal = cache[blocks]
            seen = np.asarray(Xf[tr].sum(0)).ravel() > 0
            prob, hp = _fit_predict_tuned(kind, Xf[tr][:, seen], y[tr], Xf[te][:, seen], isal[seen])
            rows.append(_row(org, drug, s_["split"], s_["split_id"], name, 0, tr, te, y, prob, (prob >= 0.5).astype(int), flag, car, hp=str(hp)))
    return rows

def run_tuned(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    tasks = sorted(df.drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_tuned_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    new = pd.DataFrame([r for rr in res for r in rr]); new.to_csv(out / "raw_tuned.csv", index=False)
    log(f"tuned baselines: {len(new)} rows"); return new

# ------------------------------------------------------------------ E2: whole-family hold-out
def novel_family_splits(y, XA, a_meta, fam_of_col, drug_tokens, seeds=range(8), frac=0.30, ctrl_frac=0.20, min_carriers=5, max_share=0.25, min_minor=10, min_cand=3):
    """Withhold whole families (all alleles whose most specific hierarchy node is the same).  See DEVIATIONS.md D5, E2."""
    n = len(y); fams = {}
    for j, f in enumerate(fam_of_col):
        if f is not None: fams.setdefault(f, []).append(j)
    cand = []
    for f, cols in sorted(fams.items()):
        if not any(a_meta.core.iat[j] and (a_meta["sub"].iat[j] & drug_tokens) for j in cols): continue
        carr = int((np.asarray(XA[:, cols].sum(1)).ravel() > 0).sum())
        if min_carriers <= carr <= max_share * n: cand.append(f)
    if len(cand) < min_cand: return []
    out = []
    for s in seeds:
        rng = np.random.RandomState(2000 + s)
        k = max(1, int(round(frac * len(cand))))
        held_f = sorted(rng.choice(len(cand), size=k, replace=False)); held_cols = sorted(j for i in held_f for j in fams[cand[i]])
        carriers = np.where(np.asarray(XA[:, held_cols].sum(1)).ravel() > 0)[0]
        non = np.setdiff1d(np.arange(n), carriers)
        if len(non) < 50 or len(carriers) < 10: continue
        try: tr, ctrl = train_test_split(non, test_size=ctrl_frac, random_state=s, stratify=y[non])
        except ValueError: continue
        te = np.concatenate([carriers, ctrl])
        if min(np.bincount(y[te], minlength=2)) < min_minor or min(np.bincount(y[tr], minlength=2)) < 10: continue
        assert np.asarray(XA[tr][:, held_cols].sum()).item() == 0, "held-out family allele present in train"
        out.append(dict(split="NOVELFAM", split_id=f"f{s}", train=tr, test=te,
                        extra={"carrier_mask": np.isin(te, carriers), "n_heldout": len(held_f), "n_cand": len(cand)}))
    return out

def _fam_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store = get_store(org, proc_dir, ref_dir); idx, y = store.pair(drug)
    toks = set(rules.get(drug, []))
    if not toks: return []
    XA = store.blocks["A"][idx]; core = store.core_sub[idx]
    tm = _token_map(store, org, ref_dir)
    hn = store.names["H"]; fam_of_col = [hn[m["first"]] if m["first"] is not None else None for m in tm]
    rule_cols = [j for j, nme in enumerate(store.core_sub_names) if nme in toks]
    rule_pred_all = (np.asarray(core[:, rule_cols].sum(1)).ravel() > 0) if rule_cols else np.zeros(len(idx), bool)
    splits = novel_family_splits(y, XA, store.a_meta, fam_of_col, toks)
    cache = {}; rows = []
    for s_ in splits:
        tr, te = s_["train"], s_["test"]
        seen_A = np.asarray(XA[tr].sum(0)).ravel() > 0
        flag = np.asarray(XA[te][:, ~seen_A].sum(1)).ravel() > 0 if (~seen_A).any() else np.zeros(len(te), bool)
        car = s_["extra"]["carrier_mask"]
        for name in FAM_MODELS:
            blocks = R.blocks_of(name)
            if blocks:
                if blocks not in cache: cache[blocks] = _design(store, idx, blocks)
                Xf, isal = cache[blocks]; seen = np.asarray(Xf[tr].sum(0)).ravel() > 0
                Xtr, Xte, isa = Xf[tr][:, seen], Xf[te][:, seen], isal[seen]
            else:
                Xtr = Xte = isa = None
            prob, pred, _, _, _ = R.fit_predict(name, Xtr, y[tr], Xte, isa, seed=0, rule_pred=rule_pred_all[te])
            rows.append(_row(org, drug, "NOVELFAM", s_["split_id"], name, 0, tr, te, y, prob, pred, flag, car,
                             n_heldout=s_["extra"]["n_heldout"], n_cand=s_["extra"]["n_cand"]))
    return rows

def run_novelfam(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path))
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    tasks = sorted(df.drop_duplicates().itertuples(index=False, name=None))
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_fam_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    new = pd.DataFrame([r for rr in res for r in rr]); new.to_csv(out / "raw_novelfam.csv", index=False)
    log(f"whole-family hold-out: {len(new)} rows, {new[['org','drug']].drop_duplicates().shape[0] if len(new) else 0} pairs"); return new
