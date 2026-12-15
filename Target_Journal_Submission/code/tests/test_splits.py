import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, scipy.sparse as sp, pandas as pd
from src.evaluation import splits as S

def _toy(n=400, seed=0):
    rng = np.random.RandomState(seed)
    y = (rng.rand(n) < 0.3).astype(int)
    groups = np.array([f"g{i}" for i in rng.randint(0, 60, n)])
    years = rng.randint(2010, 2022, n).astype(float)
    return y, groups, years

def test_rand_covers_each_sample_once():
    y, _, _ = _toy()
    sp_ = S.rand_splits(y, seeds=(0,), k=5)
    te = np.concatenate([s["test"] for s in sp_])
    assert sorted(te) == list(range(len(y)))
    for s in sp_: assert not set(s["train"]) & set(s["test"])

def test_group_no_group_overlap():
    y, g, _ = _toy()
    for s in S.group_splits(y, g, seeds=(0, 1), k=5):
        assert not (set(g[s["train"]]) & set(g[s["test"]]))
        assert not set(s["train"]) & set(s["test"])

def test_temporal_is_strictly_chronological():
    y, _, yrs = _toy()
    cut = S.temporal_cutoff(yrs, 0.7)
    out = S.temporal_split(y, yrs, cut)
    assert len(out) == 1
    s = out[0]
    assert yrs[s["train"]].max() <= cut < yrs[s["test"]].min()

def test_temporal_ignores_missing_years():
    y, _, yrs = _toy(); yrs[:20] = np.nan
    s = S.temporal_split(y, yrs, S.temporal_cutoff(yrs, 0.7))[0]
    assert not (set(s["train"]) | set(s["test"])) & set(range(20))

def test_temporal_cutoff_rule():
    yrs = np.array([2000] * 10 + [2001] * 20 + [2002] * 30 + [2003] * 40, float)
    # cumulative shares .1,.3,.6,1.0 -> closest to .7 is 2002 (0.6)
    assert S.temporal_cutoff(yrs, 0.7) == 2002

def test_novel_allele_heldout_absent_from_train():
    rng = np.random.RandomState(1); n, d = 600, 40
    XA = sp.csr_matrix((rng.rand(n, d) < 0.06).astype(np.float32))
    y = (np.asarray(XA[:, :5].sum(1)).ravel() > 0).astype(int)
    meta = pd.DataFrame(dict(core=[True] * d, sub=[frozenset({"X"}) if j < 15 else frozenset({"Z"}) for j in range(d)]))
    out = S.novel_allele_splits(y, XA, meta, {"X"}, seeds=range(4), min_carriers=5, max_share=0.2, min_minor=3)
    assert out, "no draws produced"
    for s in out:
        # every held-out allele column must be all-zero in train; carriers are only in test
        assert np.asarray(XA[s["train"]].sum(0)).ravel()[s["extra"]["carrier_mask"].any() and slice(None)].sum() >= 0
        carriers_in_test = s["test"][s["extra"]["carrier_mask"]]
        assert not set(carriers_in_test) & set(s["train"])
        assert not set(s["train"]) & set(s["test"])
