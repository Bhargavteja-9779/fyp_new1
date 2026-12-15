"""Split generators. Every generator returns a list of dicts
   {split, split_id, train, test, extra} with *positional* indices into the pair-local arrays.
Leakage invariants are asserted here (and re-tested in tests/test_splits.py)."""
import numpy as np
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold, train_test_split

def rand_splits(y, seeds=(0,), k=5):
    out = []
    for s in seeds:
        for f, (tr, te) in enumerate(StratifiedKFold(k, shuffle=True, random_state=s).split(np.zeros(len(y)), y)):
            out.append(dict(split="RAND", split_id=f"s{s}f{f}", train=tr, test=te, extra={}))
    return out

def group_splits(y, groups, seeds=(0, 1), k=5):
    out = []
    for s in seeds:
        for f, (tr, te) in enumerate(StratifiedGroupKFold(k, shuffle=True, random_state=s).split(np.zeros(len(y)), y, groups)):
            assert not (set(groups[tr]) & set(groups[te])), "group leakage"
            out.append(dict(split="GROUP", split_id=f"s{s}f{f}", train=tr, test=te, extra={}))
    return out

def temporal_cutoff(years, target=0.70):
    """Year whose cumulative isolate share is closest to `target` (ties -> earlier year). NaN years ignored."""
    yrs = np.asarray([v for v in years if np.isfinite(v)], int)
    if len(yrs) == 0: return None
    vals, cnt = np.unique(yrs, return_counts=True)
    cum = np.cumsum(cnt) / cnt.sum()
    return int(vals[int(np.argmin(np.abs(cum - target)))])

def temporal_split(y, years, cutoff, min_test=30, min_minor=10):
    has = np.isfinite(years)
    tr = np.where(has & (years <= cutoff))[0]; te = np.where(has & (years > cutoff))[0]
    if len(te) < min_test or len(tr) < min_test: return []
    if min(np.bincount(y[te], minlength=2)) < min_minor or min(np.bincount(y[tr], minlength=2)) < 10: return []
    assert years[tr].max() <= cutoff < years[te].min(), "temporal leakage"
    return [dict(split="TEMPORAL", split_id=f"y{cutoff}", train=tr, test=te, extra={"cutoff": cutoff})]

def novel_allele_splits(y, XA, a_meta, drug_tokens, seeds=range(8), frac=0.30, ctrl_frac=0.20,
                        min_carriers=5, max_share=0.10, min_minor=10):
    """Controlled unseen-allele hold-out (see PROTOCOL.md section 4)."""
    n = len(y)
    colsum = np.asarray(XA.sum(0)).ravel()
    cand = [j for j in range(XA.shape[1])
            if a_meta.core.iat[j] and (a_meta["sub"].iat[j] & drug_tokens) and min_carriers <= colsum[j] <= max_share * n]
    if len(cand) < 2: return []
    out = []
    for s in seeds:
        rng = np.random.RandomState(1000 + s)
        k = max(2, int(round(frac * len(cand))))
        held = sorted(rng.choice(cand, size=min(k, len(cand)), replace=False))
        carriers = np.where(np.asarray(XA[:, held].sum(1)).ravel() > 0)[0]
        non = np.setdiff1d(np.arange(n), carriers)
        if len(non) < 50 or len(carriers) < 10: continue
        try:
            tr, ctrl = train_test_split(non, test_size=ctrl_frac, random_state=s, stratify=y[non])
        except ValueError:
            continue
        te = np.concatenate([carriers, ctrl])
        if min(np.bincount(y[te], minlength=2)) < min_minor or min(np.bincount(y[tr], minlength=2)) < 10: continue
        assert np.asarray(XA[tr][:, held].sum()).item() == 0, "held-out allele present in train"
        out.append(dict(split="NOVEL", split_id=f"d{s}", train=tr, test=te,
                        extra={"carrier_mask": np.isin(te, carriers), "n_heldout": len(held), "n_cand": len(cand), "held": [int(h) for h in held]}))
    return out

def bioproject_splits(y, proj, min_share=0.10, min_minor=10):
    out = []
    vals, cnt = np.unique(proj, return_counts=True)
    for v, c in zip(vals, cnt):
        if c / len(y) < min_share: continue
        te = np.where(proj == v)[0]; tr = np.where(proj != v)[0]
        if min(np.bincount(y[te], minlength=2)) < min_minor or min(np.bincount(y[tr], minlength=2)) < 10: continue
        out.append(dict(split="BIOPROJECT", split_id=str(v), train=tr, test=te, extra={}))
    return out
