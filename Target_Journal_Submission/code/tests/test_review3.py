"""Novelty-extension code (DEVIATIONS D7): conformal sets, abstention rules and determinism under different hash seeds."""
import os, pathlib, subprocess, sys, textwrap
import numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.evaluation import review3 as R3
from src.statistics import review3_stats as RS

def _synthetic(n, rng):
    y = (rng.random(n) < 0.3).astype(int)
    p = np.where(y == 1, rng.beta(5, 2, n), rng.beta(2, 5, n))
    return y, p

def test_qhat_finite_sample_rule():
    s = np.arange(1, 11) / 10.0                      # n = 10, alpha = 0.1 -> k = ceil(11 * 0.9) = 10 -> the maximum
    assert R3._qhat(s) == pytest.approx(1.0)
    assert R3._qhat(np.arange(1, 9) / 10.0) == np.inf        # fewer than 9 calibration isolates: the class is always included
    assert R3._qhat(np.arange(1, 10) / 10.0) == pytest.approx(0.9)   # n = 9: k = ceil(10 * 0.9) = 9 <= n, the maximum

def test_class_conditional_coverage_on_exchangeable_data():
    rng = np.random.default_rng(1); ycal, pcal = _synthetic(4000, rng); yte, pte = _synthetic(4000, rng)
    inc0, inc1 = R3.conformal_sets(pcal, ycal, pte, mondrian=True)
    m = R3.set_metrics(inc0, inc1, yte)
    assert m["cov_R"] >= 0.87 and m["cov_S"] >= 0.87            # nominal 0.90 up to sampling error
    inc0b, inc1b = R3.conformal_sets(pcal, ycal, pte, mondrian=False)
    assert R3.set_metrics(inc0b, inc1b, yte)["cov_all"] >= 0.87

def test_set_metrics_counts():
    y = np.array([1, 1, 0, 0]); inc0 = np.array([False, True, True, False]); inc1 = np.array([True, True, False, False])
    m = R3.set_metrics(inc0, inc1, y)
    assert m["cov_R"] == 1.0 and m["cov_S"] == 0.5 and m["p_both"] == 0.25 and m["p_empty"] == 0.25 and m["size"] == pytest.approx(1.0)

def test_abstention_removes_highest_uncertainty_and_is_seeded():
    u = np.array([0.1, 0.9, 0.5, 0.9, 0.2, 0.3, 0.4, 0.0, 0.6, 0.7]); rng = np.random.default_rng(0)
    m = RS._abstain_mask(u, rng, 0.2)
    assert m.sum() == 2 and set(np.where(m)[0]) == {1, 3}
    a = RS._abstain_mask(np.zeros(100), np.random.default_rng(5), 0.1); b = RS._abstain_mask(np.zeros(100), np.random.default_rng(5), 0.1)
    assert a.sum() == 10 and (a == b).all()

def test_selective_group_helps_when_novel_isolates_are_the_errors():
    rng = np.random.default_rng(2); n = 600
    y = (rng.random(n) < 0.4).astype(int); level = ((rng.random(n) < 0.2) * rng.integers(1, 3, n)).astype(np.int8)
    prob = np.clip(np.where(y == 1, 0.8, 0.2) + rng.normal(0, 0.15, n), 0.01, 0.99)
    wrong = level > 0; prob[wrong] = 1 - prob[wrong]                      # novel isolates are confidently wrong
    pred = (prob >= 0.5).astype(int)
    rows = {(r["rule"], r["coverage"]): r for r in RS.selective_group(y, prob, pred, level, level, 3)}
    assert rows[("LEVEL", 0.9)]["ber"] < rows[("NONE", 1.0)]["ber"]        # abstaining on novel isolates removes errors
    assert rows[("LEVEL", 0.9)]["cap_err"] > 0.35                          # 10% abstained, ~120 of ~130 errors are novel isolates
    assert rows[("RAND", 0.9)]["cap_err"] == pytest.approx(0.1, abs=0.06)

CODE = textwrap.dedent("""
    import sys, hashlib, yaml; sys.path.insert(0, %r)
    import pandas as pd
    from src.evaluation import review3 as R3
    cfg = yaml.safe_load(open("config/default.yaml")); rules = yaml.safe_load(open("config/drug_rules.yaml")); h = hashlib.sha256()
    org, drug = "Neisseria_gonorrhoeae", "ciprofloxacin"
    lv = R3._levels_pair(org, drug, cfg, "data/processed", "data/reference", rules)
    cf = pd.DataFrame(R3._conformal_pair(org, drug, cfg, "data/processed", "data/reference", rules))
    ad = pd.DataFrame(R3._adapt_pair(org, drug, cfg, "data/processed", "data/reference", rules))
    for df in (lv, cf, ad): h.update(df.round(12).to_csv(index=False).encode())
    print(h.hexdigest())
""") % str(ROOT)

@pytest.mark.skipif(not (ROOT / "data" / "processed" / "Neisseria_gonorrhoeae.isolates.pkl.gz").exists(), reason="processed data not built (run_all.py --stages data)")
def test_e4_e5_e6_independent_of_hash_seed():
    out = []
    for hs in ("1", "4242"):
        r = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": hs}, capture_output=True, text=True, check=True)
        out.append(r.stdout.strip().splitlines()[-1])
    assert out[0] == out[1] and len(out[0]) == 64
