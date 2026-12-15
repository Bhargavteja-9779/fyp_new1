import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from scipy import stats
from src.statistics import analyze as A

def test_holm_matches_reference():
    p = [0.01, 0.04, 0.03, 0.005]
    # reference (R p.adjust 'holm'): 0.03, 0.06, 0.06, 0.02
    assert np.allclose(A.holm(p), [0.03, 0.06, 0.06, 0.02])

def test_bh_matches_reference():
    p = [0.01, 0.04, 0.03, 0.005]
    # R p.adjust 'BH': 0.02, 0.04, 0.04, 0.02
    assert np.allclose(A.bh(p), [0.02, 0.04, 0.04, 0.02])

def test_rank_biserial_extremes():
    assert A.rank_biserial(np.array([0.1, 0.2, 0.3])) == 1.0
    assert A.rank_biserial(np.array([-0.1, -0.2])) == -1.0
    assert abs(A.rank_biserial(np.array([1.0, -1.0]))) < 1e-12

def test_hodges_lehmann_is_walsh_median():
    d = np.array([1.0, 2.0, 3.0, 10.0])
    i, j = np.triu_indices(4)
    assert A._walsh_median(d) == np.median((d[i] + d[j]) / 2)

def test_tost_detects_equivalence_and_rejects_shift():
    rng = np.random.default_rng(0)
    d_eq = rng.normal(0.0, 0.004, 60); d_shift = rng.normal(0.05, 0.004, 60)
    assert A.tost_wilcoxon(d_eq, 0.02)[0] < 0.05
    assert A.tost_wilcoxon(d_shift, 0.02)[0] > 0.05

def test_cluster_bootstrap_ci_contains_mean():
    rng = np.random.default_rng(1); v = rng.normal(0.9, 0.05, 40); sp = np.repeat(list("abcdefgh"), 5)
    m, lo, hi, n = A.cluster_boot_mean(v, sp, n_boot=500)
    assert lo <= m <= hi and n == 40
