"""Tests for the exploratory experiments E1 (tuned baselines) and E2 (whole-family hold-out), DEVIATIONS.md D5."""
import numpy as np, pandas as pd, scipy.sparse as sp
from src.evaluation import review2 as R2

def _toy(n=600, n_fam=8, per_fam=3, seed=0):
    rng = np.random.RandomState(seed); m = n_fam * per_fam
    X = sp.csr_matrix((rng.rand(n, m) < 0.05).astype(np.float32))
    y = (rng.rand(n) < 0.4).astype(int)
    meta = pd.DataFrame(dict(core=[True] * m, sub=[frozenset({"BETA-LACTAM"})] * m))
    fam = [f"fam{j // per_fam}" for j in range(m)]
    return X, y, meta, fam

def test_family_holdout_removes_every_allele_of_each_withheld_family_from_training():
    X, y, meta, fam = _toy()
    out = R2.novel_family_splits(y, X, meta, fam, {"BETA-LACTAM"}, seeds=range(4), max_share=0.5)
    assert out, "toy design should yield splits"
    fam_cols = {}
    for j, f in enumerate(fam): fam_cols.setdefault(f, []).append(j)
    for o in out:
        assert not set(o["train"]) & set(o["test"])                                    # disjoint
        te_carry = np.asarray(X[o["test"]].sum(1)).ravel() > 0
        # every carrier of any withheld column is in test: no training isolate carries a withheld allele
        # (a withheld column is one that is absent from train although present somewhere in the data)
        train_cols = set(np.unique(X[o["train"]].nonzero()[1]))
        all_cols = set(np.unique(X.nonzero()[1]))
        missing = all_cols - train_cols
        withheld_fams = {fam[j] for j in missing}
        for f in withheld_fams:                                                         # whole family absent, not just one allele
            assert not (set(fam_cols[f]) & train_cols)
        assert o["extra"]["n_heldout"] >= 1 and o["extra"]["carrier_mask"].sum() >= 10
        assert te_carry.any()

def test_family_holdout_is_deterministic():
    X, y, meta, fam = _toy()
    a = R2.novel_family_splits(y, X, meta, fam, {"BETA-LACTAM"}, seeds=range(3), max_share=0.5)
    b = R2.novel_family_splits(y, X, meta, fam, {"BETA-LACTAM"}, seeds=range(3), max_share=0.5)
    assert len(a) == len(b) and all((p["train"] == q["train"]).all() and (p["test"] == q["test"]).all() for p, q in zip(a, b))

def test_family_holdout_needs_enough_candidate_families():
    X, y, meta, fam = _toy(n_fam=2)
    assert R2.novel_family_splits(y, X, meta, fam, {"BETA-LACTAM"}, max_share=0.5) == []
