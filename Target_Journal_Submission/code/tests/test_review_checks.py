"""Tests for the negative-control feature store and the held-out allele bookkeeping."""
import pathlib, numpy as np, pandas as pd
from src.preprocessing.features import FeatureStore
from src.evaluation import splits as S

REF = pathlib.Path(__file__).resolve().parents[1] / "data" / "reference"
TOKENS = ["blaTEM-1", "blaCTX-M-15", "blaKPC-2", "tet(A)", "aac(6')-Ib-cr", "qnrS1", "sul1", "dfrA1"]

def _fake_proc(tmp_path):
    rows = [dict(target_acc=f"ACC{i}", tokens=[TOKENS[i % len(TOKENS)]], year=2010 + i % 10, group=f"g{i}", bioproject_acc="P1") for i in range(64)]
    pd.DataFrame(rows).to_pickle(tmp_path / "Escherichia_coli_Shigella.isolates.pkl.gz")
    pd.DataFrame([dict(target_acc=f"ACC{i}", drug="ampicillin", y=i % 2) for i in range(64)]).to_pickle(tmp_path / "Escherichia_coli_Shigella.labels.pkl.gz")

def _token_sets(store, blk):
    """feature-name set per single-token isolate (token = TOKENS[i % 8])"""
    X = store.blocks[blk].tocsr(); names = store.names[blk]; out = {}
    for i in range(len(TOKENS)):
        out[TOKENS[i]] = frozenset(names[j] for j in X[i].nonzero()[1])
    return out

def test_shuffle_keeps_alleles_and_permutes_hk(tmp_path):
    _fake_proc(tmp_path)
    a = FeatureStore.build("Escherichia_coli_Shigella", str(tmp_path), str(REF))
    b = FeatureStore.build("Escherichia_coli_Shigella", str(tmp_path), str(REF), shuffle_hk_seed=1)
    assert (a.blocks["A"] != b.blocks["A"]).nnz == 0 and a.names["A"] == b.names["A"]           # allele level untouched
    for blk in ("H", "K"):
        sa, sb = _token_sets(a, blk), _token_sets(b, blk)
        have = [v for v in sa.values() if v]
        assert sorted(map(sorted, have)) == sorted(map(sorted, [v for v in sb.values() if v]))   # multiset of annotation sets preserved (permutation)
    assert any(_token_sets(a, "H")[t] != _token_sets(b, "H")[t] for t in TOKENS)              # and at least one element got a different annotation

def test_novel_split_reports_heldout_and_leaves_none_in_train():
    rng = np.random.RandomState(0); n = 400
    import scipy.sparse as sp
    X = sp.csr_matrix((rng.rand(n, 12) < 0.08).astype(np.float32)); y = (rng.rand(n) < 0.4).astype(int)
    meta = pd.DataFrame(dict(core=[True] * 12, sub=[frozenset({"BETA-LACTAM"})] * 12))
    out = S.novel_allele_splits(y, X, meta, {"BETA-LACTAM"}, seeds=range(3), min_carriers=5, max_share=0.2, min_minor=5)
    assert out and all("held" in o["extra"] and len(o["extra"]["held"]) >= 2 for o in out)
    for o in out: assert X[o["train"]][:, o["extra"]["held"]].sum() == 0
