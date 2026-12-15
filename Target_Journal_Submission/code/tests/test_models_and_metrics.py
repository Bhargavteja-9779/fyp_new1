import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, scipy.sparse as sp
from src.models.learners import mask_alleles, fit_masked_lr
from src.evaluation.metrics import compute_metrics, confusion, rates

def test_masking_only_touches_allele_columns_and_is_a_subset():
    rng = np.random.RandomState(0)
    X = sp.csr_matrix((rng.rand(200, 30) < 0.3).astype(np.float32))
    is_allele = np.array([True] * 10 + [False] * 20)
    M = mask_alleles(X, is_allele, 0.5, np.random.RandomState(1))
    assert (M[:, 10:] != X[:, 10:]).nnz == 0            # hierarchy/attribute columns untouched
    assert (M[:, :10] > X[:, :10]).nnz == 0              # never creates entries
    frac = M[:, :10].nnz / X[:, :10].nnz
    assert 0.4 < frac < 0.6                              # ~ (1-p) kept

def test_masking_p0_is_identity_and_p1_clears_alleles():
    X = sp.csr_matrix(np.ones((20, 6), np.float32)); is_allele = np.array([True, True, False, False, False, False])
    assert (mask_alleles(X, is_allele, 0.0, np.random.RandomState(0)) != X).nnz == 0
    M = mask_alleles(X, is_allele, 1.0, np.random.RandomState(0))
    assert M[:, :2].nnz == 0 and M[:, 2:].nnz == 20 * 4

def test_masked_lr_uses_parent_when_allele_missing():
    # allele feature a perfectly predicts y, parent feature p is also perfectly predictive; with masking the model must rely on p.
    rng = np.random.RandomState(0); n = 400
    y = (rng.rand(n) < 0.4).astype(int)
    X = sp.csr_matrix(np.c_[y, y].astype(np.float32))      # col0 = allele, col1 = parent
    is_allele = np.array([True, False])
    m = fit_masked_lr(X, y, is_allele, p=0.5, K=5, seed=0)
    assert m.coef_[0, 1] > 0.5 * m.coef_[0, 0]             # parent gets substantial weight
    Xt = sp.csr_matrix(np.c_[np.zeros(n), y].astype(np.float32))  # unseen allele (zero), parent present
    acc = ((m.predict_proba(Xt)[:, 1] >= 0.5) == y).mean()
    assert acc > 0.9

def test_confusion_and_rates():
    y = np.array([1, 1, 1, 0, 0, 0, 0, 0]); p = np.array([1, 0, 0, 0, 0, 0, 1, 1])
    c = confusion(y, p); assert c == dict(tp=1, fp=2, tn=3, fn=2)
    r = rates(c); assert abs(r["vme"] - 2 / 3) < 1e-9 and abs(r["me"] - 2 / 5) < 1e-9
    assert abs(r["ba"] - np.mean([1 / 3, 3 / 5])) < 1e-9

def test_metrics_single_class_does_not_crash():
    m = compute_metrics(np.zeros(10, int), np.zeros(10, int), np.zeros(10))
    assert np.isnan(m["auroc"]) and np.isnan(m["mcc"])
