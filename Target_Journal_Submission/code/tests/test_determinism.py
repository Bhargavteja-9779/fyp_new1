"""The feature vocabulary (column order) must not depend on Python's string-hash seed: unseen-allele draws pick columns by index, so a hash-dependent order
made results differ between processes (found by the fresh-clone reproducibility audit)."""
import hashlib, os, pathlib, subprocess, sys, textwrap
import pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
CODE = textwrap.dedent("""
    import sys, hashlib, pickle; sys.path.insert(0, %r)
    from src.preprocessing.features import FeatureStore
    s = FeatureStore.build("Neisseria_gonorrhoeae", "data/processed", "data/reference"); h = hashlib.sha256()
    for b in ("A", "H", "K"): h.update(pickle.dumps(s.names[b])); h.update(s.blocks[b].indices.tobytes())
    print(h.hexdigest())
""") % str(ROOT)

@pytest.mark.skipif(not (ROOT / "data" / "processed" / "Neisseria_gonorrhoeae.isolates.pkl.gz").exists(), reason="processed data not built (run_all.py --stages data)")
def test_vocabulary_order_independent_of_hash_seed():
    out = []
    for hs in ("1", "12345"):
        r = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": hs}, capture_output=True, text=True, check=True)
        out.append(r.stdout.strip())
    assert out[0] == out[1] and len(out[0]) == 64


CODE_DROPOUT = textwrap.dedent("""
    import sys, hashlib; sys.path.insert(0, %r)
    import numpy as np
    from src.preprocessing.features import get_store
    from src.preprocessing.hierarchy import Catalog
    from src.evaluation.robustness import token_maps, perturb_rows
    s = get_store("Neisseria_gonorrhoeae", "data/processed", "data/reference"); tm = token_maps(s, Catalog("data/reference"))
    out = perturb_rows(s, list(range(300)), 0.3, np.random.default_rng(7), tm); h = hashlib.sha256()
    for b in sorted(out): m = out[b].tocsr(); m.sort_indices(); h.update(m.indices.tobytes()); h.update(m.indptr.tobytes())
    print(h.hexdigest())
""") % str(ROOT)

@pytest.mark.skipif(not (ROOT / "data" / "processed" / "Neisseria_gonorrhoeae.isolates.pkl.gz").exists(), reason="processed data not built (run_all.py --stages data)")
def test_element_dropout_independent_of_hash_seed():
    """perturb_rows draws one random number per detected element, so the order in which elements are visited decides which are dropped (found by the full re-run, DEVIATIONS D6)."""
    out = []
    for hs in ("1", "12345"):
        r = subprocess.run([sys.executable, "-c", CODE_DROPOUT], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": hs}, capture_output=True, text=True, check=True)
        out.append(r.stdout.strip())
    assert out[0] == out[1] and len(out[0]) == 64
