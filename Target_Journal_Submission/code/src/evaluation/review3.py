"""Novelty extension: deployment safeguards for genotype-based susceptibility prediction (experiments/DEVIATIONS.md D7; exploratory, pre-specified before running).

E4  Graded novelty level of each test isolate (0 none, 1 unseen allele with a known family/site, 2 unseen allele without a known family/site) from the training fold only;
    used afterwards for selective prediction (abstention) from the saved predictions of the main run (no model is refitted here).
E5  Class-conditional (Mondrian) split-conformal prediction with three calibration designs: RAND (random 25% of the training fold), SIM (the controlled unseen-allele
    hold-out of PROTOCOL.md section 4 applied inside the training fold) and LAST (most recent 25% of the training fold; TEMPORAL only).
E6  Adaptation: the first k = 0, 1, 3, 10 labelled carriers of the withheld alleles are added to the training fold of the unseen-allele hold-out.
Every iteration is in sorted order and every random generator is seeded (lessons of D4 and D6)."""
import math, pathlib, warnings
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from joblib import Parallel, delayed
from sklearn.model_selection import train_test_split
from ..preprocessing.features import get_store
from ..models import registry as R
from . import splits as S
from .metrics import compute_metrics, confusion
from .review_checks import _pair_setup, _token_map
from .review2 import _design

ALPHA = 0.10                 # conformal miscoverage level
CAL_FRAC = 0.25              # share of the training fold used for calibration (RAND, LAST)
MIN_CLASS_CAL = 9            # fewer calibration isolates of a class than this: the class is always included in the set (finite-sample rule for alpha = 0.10)
CONF_MODELS = ["LR-A", "Proposed"]
ADAPT_MODELS = ["R1", "LR-A", "GBT-A", "Proposed"]
ADAPT_K = (0, 1, 3, 10)
ADAPT_RESERVE = 10
ADAPT_MIN_CARRIERS = 15

# ------------------------------------------------------------------ E4: novelty levels
def novelty_levels(XA, XH, tm, a_meta, drug_tokens, tr, te):
    """Per test isolate: level (0/1/2) from all unseen alleles and level_rel from the unseen alleles that are core elements with a subclass in the a-priori drug table."""
    cA = np.asarray(XA[tr].sum(0)).ravel(); cH = np.asarray(XH[tr].sum(0)).ravel()
    Xt = XA[te].tocsc(); lev = np.zeros(len(te), np.int8); rel = np.zeros(len(te), np.int8)
    for j in np.where(cA == 0)[0]:
        r = Xt[:, j].nonzero()[0]
        if len(r) == 0: continue
        m = tm[j]; l = 1 if (m["first"] is not None and cH[m["first"]] > 0) else 2
        lev[r] = np.maximum(lev[r], l)
        if a_meta.core.iat[j] and (a_meta["sub"].iat[j] & drug_tokens): rel[r] = np.maximum(rel[r], l)
    return lev, rel

def _levels_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    toks = set(rules.get(drug, [])); tm = _token_map(store, org, ref_dir)
    XA, XH = store.blocks["A"][idx], store.blocks["H"][idx]; acc = store.iso.target_acc.values[idx]; frames = []
    for s_ in splits:
        tr, te = s_["train"], s_["test"]
        lev, rel = novelty_levels(XA, XH, tm, store.a_meta, toks, tr, te)
        frames.append(pd.DataFrame(dict(org=org, drug=drug, split=s_["split"], split_id=s_["split_id"], target_acc=acc[te], level=lev, level_rel=rel)))
    return pd.concat(frames, ignore_index=True) if frames else None

# ------------------------------------------------------------------ shared helpers
def _fit_probs(store, idx, y, cache, name, fit_rows, eval_rows_list, seed=0):
    """Fit model `name` on `fit_rows` (pair-local positions) and return the probabilities for each array in `eval_rows_list`."""
    blocks = R.blocks_of(name)
    if blocks not in cache: cache[blocks] = _design(store, idx, blocks)
    Xf, isal = cache[blocks]
    seen = np.asarray(Xf[fit_rows].sum(0)).ravel() > 0
    Xtr = Xf[fit_rows][:, seen]; stacked = sp.vstack([Xf[r][:, seen] for r in eval_rows_list], format="csr")
    prob, _, _, _, _ = R.fit_predict(name, Xtr, y[fit_rows], stacked, isal[seen], seed=seed)
    out, a = [], 0
    for r in eval_rows_list: out.append(prob[a:a + len(r)]); a += len(r)
    return out

def _qhat(scores, alpha=ALPHA, min_n=MIN_CLASS_CAL):
    n = len(scores)
    if n < min_n: return np.inf
    k = math.ceil((n + 1) * (1 - alpha))
    return np.inf if k > n else float(np.sort(scores)[k - 1])

def conformal_sets(p_cal, y_cal, p_te, mondrian=True, alpha=ALPHA):
    """Inclusion indicators (inc0, inc1) for every test isolate; score = 1 - probability of the candidate class."""
    s_true = np.where(y_cal == 1, 1 - p_cal, p_cal)            # 1 - p(true class)
    if mondrian: q0, q1 = _qhat(s_true[y_cal == 0], alpha), _qhat(s_true[y_cal == 1], alpha)
    else: q0 = q1 = _qhat(s_true, alpha)
    return (p_te <= q0), ((1 - p_te) <= q1)                    # class 0 included if 1 - p(0) = p <= q0; class 1 if 1 - p <= q1

def set_metrics(inc0, inc1, y, flagged=None, carriers=None):
    R_, S_ = y == 1, y == 0; single = inc0 ^ inc1; pred_single = np.where(inc1, 1, 0)
    m = dict(cov_R=float(inc1[R_].mean()) if R_.any() else np.nan, cov_S=float(inc0[S_].mean()) if S_.any() else np.nan,
             cov_all=float(np.where(y == 1, inc1, inc0).mean()), size=float((inc0.astype(int) + inc1.astype(int)).mean()),
             p_single=float(single.mean()), p_both=float((inc0 & inc1).mean()), p_empty=float((~inc0 & ~inc1).mean()),
             single_err=float((pred_single[single] != y[single]).mean()) if single.any() else np.nan, n_R=int(R_.sum()), n_S=int(S_.sum()))
    for nm, mask in (("flag", flagged), ("car", carriers)):
        if mask is None: m[f"cov_R_{nm}"] = np.nan; m[f"n_R_{nm}"] = 0; continue
        k = R_ & mask; m[f"cov_R_{nm}"] = float(inc1[k].mean()) if k.any() else np.nan; m[f"n_R_{nm}"] = int(k.sum())
    return m

# ------------------------------------------------------------------ E5: conformal prediction
def _cal_designs(split, y, XA, years, a_meta, toks, tr, nv_cfg):
    """Return {design: (proper_train_positions, calibration_positions, fallback_flag)} in pair-local positions."""
    out = {}
    try:
        p_, c_ = train_test_split(np.arange(len(tr)), test_size=CAL_FRAC, random_state=0, stratify=y[tr])
        rand = (tr[np.sort(p_)], tr[np.sort(c_)])
    except ValueError:
        return {}
    out["RAND"] = (*rand, False)
    sim = []
    if toks:
        sim = S.novel_allele_splits(y[tr], XA[tr], a_meta, toks, seeds=[0], frac=nv_cfg["frac"], ctrl_frac=nv_cfg["ctrl_frac"],
                                    min_carriers=nv_cfg["min_carriers"], max_share=nv_cfg["max_share"], min_minor=nv_cfg["min_minor"])
    out["SIM"] = (tr[np.sort(sim[0]["train"])], tr[np.sort(sim[0]["test"])], False) if sim else (*rand, True)
    if split == "TEMPORAL":
        order = np.argsort(years[tr], kind="stable"); n_cal = int(math.ceil(CAL_FRAC * len(tr)))
        out["LAST"] = (tr[np.sort(order[:-n_cal])], tr[np.sort(order[-n_cal:])], False)
    return out

def _conformal_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    toks = set(rules.get(drug, [])); years = store.iso.iloc[idx]["year"].values.astype(float); XA = store.blocks["A"][idx]
    nv = cfg["splits"]["novel"]; cache = {}; rows = []
    for s_ in splits:
        tr, te = s_["train"], s_["test"]
        seen_A = np.asarray(XA[tr].sum(0)).ravel() > 0
        flag = np.asarray(XA[te][:, ~seen_A].sum(1)).ravel() > 0 if (~seen_A).any() else np.zeros(len(te), bool)
        car = s_["extra"].get("carrier_mask")
        for design, (prop, cal, fb) in _cal_designs(s_["split"], y, XA, years, store.a_meta, toks, tr, nv).items():
            for name in CONF_MODELS:
                p_cal, p_te = _fit_probs(store, idx, y, cache, name, prop, [cal, te])
                base = compute_metrics(y[te], (p_te >= 0.5).astype(int), p_te)
                for variant, mond in (("mondrian", True), ("marginal", False)):
                    inc0, inc1 = conformal_sets(p_cal, y[cal], p_te, mondrian=mond)
                    rows.append(dict(org=org, drug=drug, split=s_["split"], split_id=s_["split_id"], model=name, design=design, variant=variant, fallback=int(fb),
                                     n_prop=len(prop), n_cal=len(cal), n_cal_R=int(y[cal].sum()), n_cal_S=int((y[cal] == 0).sum()), n_test=len(te),
                                     ba_base=base["ba"], **set_metrics(inc0, inc1, y[te], flag, car)))
    return rows

# ------------------------------------------------------------------ E6: adaptation
def _adapt_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store, idx, y, splits = _pair_setup(org, drug, cfg, proc_dir, ref_dir, rules)
    toks = set(rules.get(drug, [])); core = store.core_sub[idx]
    rule_cols = [j for j, nme in enumerate(store.core_sub_names) if nme in toks]
    rule_all = (np.asarray(core[:, rule_cols].sum(1)).ravel() > 0) if rule_cols else np.zeros(len(idx), bool)
    cache = {}; rows = []
    for s_ in splits:
        if s_["split"] != "NOVEL": continue
        tr, te, car = s_["train"], s_["test"], s_["extra"]["carrier_mask"]
        if car.sum() < ADAPT_MIN_CARRIERS: continue
        draw = int(s_["split_id"][1:]); rng = np.random.RandomState(3000 + draw)
        res = rng.permutation(np.where(car)[0])[:ADAPT_RESERVE]; keep = np.setdiff1d(np.arange(len(te)), res)
        te_k, car_k = te[keep], car[keep]
        for k in ADAPT_K:
            tr_k = np.concatenate([tr, te[res[:k]]])
            for name in ADAPT_MODELS:
                if name == "R1":
                    if k != 0: continue                     # a rule does not learn: one reference row per draw (k = 0)
                    pred, prob = rule_all[te_k].astype(int), None
                else:
                    prob = _fit_probs(store, idx, y, cache, name, tr_k, [te_k])[0]; pred = (prob >= 0.5).astype(int)
                m = compute_metrics(y[te_k], pred, prob); c = confusion(y[te_k][car_k], pred[car_k]) if car_k.any() else dict(tp=0, fp=0, tn=0, fn=0)
                rows.append(dict(org=org, drug=drug, split_id=s_["split_id"], model=name, k=k, n_carriers=int(car.sum()), n_test=len(te_k), n_train=len(tr_k),
                                 car_tp=c["tp"], car_fn=c["fn"], **m))
    return rows

# ------------------------------------------------------------------ drivers
def _tasks(out, cfg=None):
    df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    return sorted(df.drop_duplicates().itertuples(index=False, name=None))

def run_review3(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", force=False, log=print):
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path)); tasks = _tasks(out)
    if force or not (out / "novelty_levels.parquet").exists():
        res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_levels_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
        lv = pd.concat([r for r in res if r is not None], ignore_index=True); lv.to_parquet(out / "novelty_levels.parquet", index=False)
        log(f"E4 novelty levels: {len(lv)} test isolates")
    if force or not (out / "raw_conformal.csv").exists():
        res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_conformal_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
        cf = pd.DataFrame([r for rr in res for r in rr]); cf.to_csv(out / "raw_conformal.csv", index=False); log(f"E5 conformal: {len(cf)} rows")
    if force or not (out / "raw_adapt.csv").exists():
        res = Parallel(n_jobs=cfg["n_jobs"])(delayed(_adapt_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
        ad = pd.DataFrame([r for rr in res for r in rr]); ad.to_csv(out / "raw_adapt.csv", index=False); log(f"E6 adaptation: {len(ad)} rows")
