"""Training/inference time, parameters and peak memory on the largest species-drug pair. Each model is fitted in a fresh subprocess so that
ru_maxrss (peak resident set) is attributable to that model; the memory of a 'load only' subprocess is subtracted."""
import json, subprocess, sys, pathlib, textwrap
CODE = textwrap.dedent("""
    import sys, json, time, resource, numpy as np, warnings
    warnings.filterwarnings("ignore")
    sys.path.insert(0, ROOT)
    from src.preprocessing.features import get_store
    from src.models import registry as R
    import scipy.sparse as sp
    st = get_store(ORG, "data/processed", "data/reference"); idx, y = st.pair(DRUG)
    rng = np.random.RandomState(0); perm = rng.permutation(len(y)); k = int(0.8 * len(y)); tr, te = perm[:k], perm[k:]
    out = {"model": MODEL}
    if MODEL != "LOAD":
        blocks = R.blocks_of(MODEL)
        X = sp.hstack([st.blocks[b][idx] for b in blocks], format="csr"); isal = np.concatenate([np.full(st.blocks[b].shape[1], b == "A") for b in blocks])
        seen = np.asarray(X[tr].sum(0)).ravel() > 0; Xtr, Xte, isal = X[tr][:, seen], X[te][:, seen], isal[seen]
        t0 = time.perf_counter(); prob, pred, tf, tp, npar = R.fit_predict(MODEL, Xtr, y[tr], Xte, isal, seed=0)
        out.update(n_train=int(len(tr)), n_test=int(len(te)), n_features=int(Xtr.shape[1]), fit_s=tf, predict_s=tp, predict_ms_per_isolate=1000 * tp / len(te), n_params=int(npar))
    out["maxrss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    print("JSON" + json.dumps(out))
""")
def run(org="Escherichia_coli_Shigella", drug="ampicillin", models=("LR-A", "Proposed", "GBT-A", "RF-A", "MLP-A", "LR-H", "GBT-MR"), out_path=None, log=print):
    root = str(pathlib.Path(__file__).resolve().parents[2]); res = {}
    for m in ("LOAD",) + tuple(models):
        code = f"ROOT={root!r}; ORG={org!r}; DRUG={drug!r}; MODEL={m!r}\n" + CODE
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=root, env={**__import__("os").environ, "OMP_NUM_THREADS": "1"})
        line = [l for l in p.stdout.splitlines() if l.startswith("JSON")]
        if not line: log("efficiency failure", m, p.stderr[-300:]); continue
        res[m] = json.loads(line[0][4:])
    base = res["LOAD"]["maxrss_mb"]
    for m, r in res.items(): r["extra_peak_mb"] = r["maxrss_mb"] - base
    out = {"pair": f"{org}|{drug}", "note": "single 80/20 random split, 1 thread; extra_peak_mb = peak RSS minus a load-only process", "models": res}
    if out_path: json.dump(out, open(out_path, "w"), indent=1)
    return out
