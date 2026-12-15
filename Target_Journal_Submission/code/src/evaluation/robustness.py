"""Exploratory robustness / generalisation experiments (PROTOCOL.md section 9).

experiments (all on the SNP-cluster GROUP fold set of seed 0 and on the TEMPORAL split, unless noted)
  label_noise      random flips of training labels (5 %, 10 %); test labels untouched
  element_dropout  each detected element is removed from *test* isolates with prob 10 % / 30 % (missed detections)
  train_size       training fold sub-sampled to 10 / 25 / 50 % (stratified)
  minority_down    minority class of the training fold reduced to 50 / 20 % of its size
  bioproject       leave-one-bioproject-out (projects holding >=10 % of a species' isolates)
  loso             leave-one-species-out for drugs with eligible pairs in >=3 species (pooled-species training, shared token vocabulary)
"""
import time, pathlib, warnings, zlib
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from joblib import Parallel, delayed
from ..preprocessing.features import get_store
from ..preprocessing.hierarchy import Catalog, TAXGROUP, element_features
from ..models import registry as R
from . import splits as S
from .metrics import compute_metrics
from .run_experiments import eligible_pairs

ROB_MODELS = ["R1", "LR-A", "GBT-A", "Proposed"]
LABEL_NOISE = [0.05, 0.10]
DROPOUT = [0.10, 0.30]
TRAIN_FRAC = [0.10, 0.25, 0.50]
MINOR_FRAC = [0.5, 0.2]

def token_maps(store, cat):
    tg = TAXGROUP[store.org]
    idx = {b: {n: i for i, n in enumerate(store.names[b])} for b in "AHK"}
    sidx = {n: i for i, n in enumerate(store.core_sub_names)}
    tm = {}
    for toks in store.iso.tokens:
        for t in toks:
            if t in tm: continue
            a, h, k, d = element_features(t, tg, cat)
            tm[t] = dict(A=[idx["A"][f] for f in a], H=[idx["H"][f] for f in h], K=[idx["K"][f] for f in k],
                         S=[sidx[s] for s in d["sub"] if s in sidx] if (d["core"] and d["complete"]) else [])
    return tm

def perturb_rows(store, rows, q, rng, tm):
    """Return CSR blocks A,H,K,S (len(rows) x n_cols) after removing every detected element independently with prob q."""
    out = {}
    nc = dict(A=len(store.names["A"]), H=len(store.names["H"]), K=len(store.names["K"]), S=len(store.core_sub_names))
    ri = {b: [] for b in nc}; ci = {b: [] for b in nc}
    for r, i in enumerate(rows):
        for t in sorted(set(store.iso.tokens.iloc[i])):  # sorted: set order depends on PYTHONHASHSEED and rng.random() is drawn per element (DEVIATIONS D6)
            if rng.random() < q: continue
            for b in nc:
                for c in tm[t][b]: ri[b].append(r); ci[b].append(c)
    for b in nc:
        m = sp.csr_matrix((np.ones(len(ri[b]), np.float32), (ri[b], ci[b])), shape=(len(rows), nc[b])); m.data[:] = 1.0; out[b] = m
    return out

def _hstack(blocks_map, blocks):
    return sp.hstack([blocks_map[b] for b in blocks], format="csr")

def _is_allele(store, blocks):
    return np.concatenate([np.full(store.blocks[b].shape[1], b == "A") for b in blocks])

def _fit_eval(name, store, y, tr, te, ytr, Xte_blocks, rule_pred_te, rule_pred_all_tr_unused=None, seed=0, idx=None, Xtr_blocks=None):
    blocks = R.blocks_of(name)
    if blocks:
        Xtr = _hstack(Xtr_blocks, blocks); Xte = _hstack(Xte_blocks, blocks); isal = _is_allele(store, blocks)
        seen = np.asarray(Xtr.sum(0)).ravel() > 0
        Xtr, Xte, isal = Xtr[:, seen], Xte[:, seen], isal[seen]
    else:
        Xtr = Xte = isal = None
    prob, pred, tf, tp, npar = R.fit_predict(name, Xtr, ytr, Xte, isal, seed=seed, rule_pred=rule_pred_te)
    return prob, pred

def _subsample(y, frac, rng, kind):
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    if kind == "train_size":
        kp = max(5, int(round(frac * len(pos)))); kn = max(5, int(round(frac * len(neg))))
    else:  # minority_down
        minority_pos = len(pos) <= len(neg)
        kp = max(5, int(round(frac * len(pos)))) if minority_pos else len(pos)
        kn = len(neg) if minority_pos else max(5, int(round(frac * len(neg))))
    kp, kn = min(kp, len(pos)), min(kn, len(neg))
    return np.sort(np.concatenate([rng.choice(pos, kp, replace=False), rng.choice(neg, kn, replace=False)]))

def run_pair_robust(org, drug, cfg, proc_dir, ref_dir, rules):
    warnings.filterwarnings("ignore")
    store = get_store(org, proc_dir, ref_dir)
    cat = Catalog(ref_dir); tm = token_maps(store, cat)
    idx, y = store.pair(drug); iso = store.iso.iloc[idx]
    groups = iso["group"].values; years = iso["year"].values.astype(float); proj = iso["bioproject_acc"].fillna("NA").values
    toks = set(rules.get(drug, [])); sp_cfg = cfg["splits"]
    rule_cols = [j for j, nme in enumerate(store.core_sub_names) if nme in toks]
    core_all = store.core_sub[idx]
    def rule_from(core): return (np.asarray(core[:, rule_cols].sum(1)).ravel() > 0).astype(int) if rule_cols else np.zeros(core.shape[0], int)
    models = [m for m in ROB_MODELS if not (m == "R1" and not toks)]
    base = [s for s in S.group_splits(y, groups, seeds=[0], k=5)]
    cut = S.temporal_cutoff(years, sp_cfg["temporal"]["target_share"])
    if cut is not None: base += S.temporal_split(y, years, cut, sp_cfg["temporal"]["min_test"], sp_cfg["temporal"]["min_minor"])
    full = {b: store.blocks[b][idx] for b in "AHK"}
    rows = []
    def add(exp, level, sp_, name, y_te, pred, prob):
        m = compute_metrics(y_te, pred, prob)
        rows.append(dict(org=org, drug=drug, experiment=exp, level=level, split=sp_["split"], split_id=sp_["split_id"], model=name,
                         n_train=len(sp_["train"]), n_test=len(sp_["test"]), **m))
    for sp_ in base:
        tr, te = sp_["train"], sp_["test"]; ytr, yte = y[tr], y[te]
        Xtr_full = {b: full[b][tr] for b in "AHK"}; Xte_full = {b: full[b][te] for b in "AHK"}
        rp_te = rule_from(core_all[te])
        # (a) label noise
        for q in LABEL_NOISE:
            rng = np.random.default_rng(1000 + zlib.crc32(f'{sp_["split"]}{sp_["split_id"]}{q}'.encode()) % 100000)
            flip = rng.random(len(ytr)) < q; yn = np.where(flip, 1 - ytr, ytr)
            if len(np.unique(yn)) < 2: continue
            for name in models:
                if name == "R1": continue
                prob, pred = _fit_eval(name, store, y, tr, te, yn, Xte_full, rp_te, Xtr_blocks=Xtr_full)
                add("label_noise", q, sp_, name, yte, pred, prob)
        # (b) element dropout at test time
        for q in DROPOUT:
            rng = np.random.default_rng(2000 + zlib.crc32(f'{sp_["split"]}{sp_["split_id"]}{q}'.encode()) % 100000)
            pert = perturb_rows(store, idx[te], q, rng, tm)
            rp = rule_from(pert["S"])
            Xte_p = {b: pert[b] for b in "AHK"}
            for name in models:
                prob, pred = _fit_eval(name, store, y, tr, te, ytr, Xte_p, rp, Xtr_blocks=Xtr_full)
                add("element_dropout", q, sp_, name, yte, pred, prob)
        # (c) training-set size and (d) minority down-sampling
        for kind, levels in (("train_size", TRAIN_FRAC), ("minority_down", MINOR_FRAC)):
            for frac in levels:
                rng = np.random.default_rng(3000 + zlib.crc32(f'{sp_["split"]}{sp_["split_id"]}{kind}{frac}'.encode()) % 100000)
                sub = _subsample(ytr, frac, rng, kind)
                Xtr_s = {b: Xtr_full[b][sub] for b in "AHK"}
                if len(np.unique(ytr[sub])) < 2: continue
                for name in models:
                    if name == "R1": continue
                    prob, pred = _fit_eval(name, store, y, tr, te, ytr[sub], Xte_full, rp_te, Xtr_blocks=Xtr_s)
                    add(kind, frac, sp_, name, yte, pred, prob)
    # (e) leave-one-bioproject-out
    for sp_ in S.bioproject_splits(y, proj, min_share=sp_cfg["bioproject"]["min_share"]):
        tr, te = sp_["train"], sp_["test"]
        if len(te) < 30 or min(y[te].sum(), len(te) - y[te].sum()) < 5 or len(np.unique(y[tr])) < 2: continue
        Xtr = {b: full[b][tr] for b in "AHK"}; Xte = {b: full[b][te] for b in "AHK"}; rp = rule_from(core_all[te])
        for name in models:
            prob, pred = _fit_eval(name, store, y, tr, te, y[tr], Xte, rp, Xtr_blocks=Xtr)
            add("bioproject", sp_["split_id"], sp_, name, y[te], pred, prob)
    return rows

def run_loso(cfg, proc_dir, ref_dir, rules, pairs_by_org, log=print):
    """Leave-one-species-out on a shared (name-aligned) feature space."""
    by_drug = {}
    for org, drugs in pairs_by_org.items():
        for d in drugs: by_drug.setdefault(d, []).append(org)
    rows = []
    stores = {o: get_store(o, proc_dir, ref_dir) for o in pairs_by_org}
    for drug, orgs in sorted(by_drug.items()):
        if len(orgs) < 3: continue
        data = {}
        for o in orgs:
            st = stores[o]; idx, y = st.pair(drug); data[o] = (st, idx, y)
        vocab = {b: {} for b in "AHK"}
        for o in orgs:
            for b in "AHK":
                for n in data[o][0].names[b]: vocab[b].setdefault(n, len(vocab[b]))
        def mats(o):
            st, idx, y = data[o]; out = {}
            for b in "AHK":
                m = st.blocks[b][idx].tocoo(); cmap = np.array([vocab[b][n] for n in st.names[b]], int)
                out[b] = sp.csr_matrix((m.data, (m.row, cmap[m.col])), shape=(len(idx), len(vocab[b])))
            return out
        M = {o: mats(o) for o in orgs}
        toks = set(rules.get(drug, []))
        for held in orgs:
            others = [o for o in orgs if o != held]
            ytr = np.concatenate([data[o][2] for o in others]); yte = data[held][2]
            if len(np.unique(ytr)) < 2 or len(np.unique(yte)) < 2: continue
            Xtr = {b: sp.vstack([M[o][b] for o in others], format="csr") for b in "AHK"}; Xte = M[held]
            st, idx, _ = data[held]
            rcols = [j for j, nme in enumerate(st.core_sub_names) if nme in toks]
            rp = (np.asarray(st.core_sub[idx][:, rcols].sum(1)).ravel() > 0).astype(int) if rcols else np.zeros(len(idx), int)
            for name in ["R1", "LR-A", "GBT-A", "Proposed"]:
                if name == "R1" and not toks: continue
                blocks = R.blocks_of(name)
                if blocks:
                    A = sp.hstack([Xtr[b] for b in blocks], format="csr"); B = sp.hstack([Xte[b] for b in blocks], format="csr")
                    isal = np.concatenate([np.full(len(vocab[b]), b == "A") for b in blocks])
                    seen = np.asarray(A.sum(0)).ravel() > 0
                    A, B, isal = A[:, seen], B[:, seen], isal[seen]
                else:
                    A = B = isal = None
                prob, pred, *_ = R.fit_predict(name, A, ytr, B, isal, seed=0, rule_pred=rp)
                m = compute_metrics(yte, pred, prob)
                rows.append(dict(org=held, drug=drug, experiment="loso", level=len(others), split="LOSO", split_id=held, model=name,
                                 n_train=len(ytr), n_test=len(yte), **m))
        log(f"LOSO {drug}: {len(orgs)} species")
    return rows

def run_robustness(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", force=False, log=print):
    out = pathlib.Path(out_dir); target = out / "raw_robustness.csv"
    if target.exists() and not force:
        log("robustness: exists, skipping"); return pd.read_csv(target)
    rules = yaml.safe_load(open(rules_path)); tasks = []; pairs_by_org = {}
    for org in cfg["organisms"]:
        store = get_store(org, proc_dir, ref_dir); drugs = eligible_pairs(store, cfg["inclusion"])
        if cfg.get("max_pairs_per_org"): drugs = drugs[: cfg["max_pairs_per_org"]]
        pairs_by_org[org] = drugs; tasks += [(org, d) for d in drugs]
    log(f"robustness: {len(tasks)} pairs")
    t0 = time.time()
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(run_pair_robust)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    rows = [r for rr in res for r in rr]
    rows += run_loso(cfg, proc_dir, ref_dir, rules, pairs_by_org, log=log)
    df = pd.DataFrame(rows); df.to_csv(target, index=False)
    log(f"robustness done: {len(df)} rows in {time.time()-t0:.0f}s")
    return df
