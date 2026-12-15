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
        tr = tr[: max(20, int(FRAC * len(tr)))]; Xtr = Xtr[: len(tr)] if FRAC < 1 else Xtr
        if FRAC < 1: seen = np.asarray(X[tr].sum(0)).ravel() > 0; Xtr, Xte2, isal2 = X[tr][:, seen], X[te][:, seen], np.concatenate([np.full(st.blocks[b].shape[1], b == "A") for b in blocks])[seen]
        else: Xte2, isal2 = Xte, isal
        fits, preds = [], []
        for rep in range(REP):                                   # median of REP repeated fits (timing noise); memory is the peak over all repeats
            prob, pred, tf, tp, npar = R.fit_predict(MODEL, Xtr, y[tr], Xte2, isal2, seed=0); fits.append(tf); preds.append(tp)
        tf, tp = float(np.median(fits)), float(np.median(preds))
        out.update(n_train=int(len(tr)), n_test=int(len(te)), n_features=int(Xtr.shape[1]), fit_s=tf, fit_s_all=fits, predict_s=tp, predict_ms_per_isolate=1000 * tp / len(te), n_params=int(npar))
    out["maxrss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    print("JSON" + json.dumps(out))
""")
def _one(root, org, drug, m, frac=1.0, rep=3):
    code = f"ROOT={root!r}; ORG={org!r}; DRUG={drug!r}; MODEL={m!r}; FRAC={frac!r}; REP={rep!r}\n" + CODE
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=root, env={**__import__("os").environ, "OMP_NUM_THREADS": "1"})
    line = [l for l in p.stdout.splitlines() if l.startswith("JSON")]
    return json.loads(line[0][4:]) if line else None

def run(org="Escherichia_coli_Shigella", drug="ampicillin", models=("LR-A", "Proposed", "GBT-A", "RF-A", "MLP-A", "LR-H", "GBT-MR"), out_path=None, log=print,
        scale_models=("LR-A", "Proposed", "GBT-A"), fractions=(0.1, 0.25, 0.5, 1.0)):
    root = str(pathlib.Path(__file__).resolve().parents[2]); res = {}
    for m in ("LOAD",) + tuple(models):
        code = f"ROOT={root!r}; ORG={org!r}; DRUG={drug!r}; MODEL={m!r}; FRAC=1.0; REP=3\n" + CODE
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=root, env={**__import__("os").environ, "OMP_NUM_THREADS": "1"})
        line = [l for l in p.stdout.splitlines() if l.startswith("JSON")]
        if not line: log("efficiency failure", m, p.stderr[-300:]); continue
        res[m] = json.loads(line[0][4:])
    base = res["LOAD"]["maxrss_mb"]
    for m, r in res.items(): r["extra_peak_mb"] = r["maxrss_mb"] - base
    scaling = []                                                  # scalability: fit time and memory against the size of the training set (same pair, same 80/20 split)
    for m in scale_models:
        for fr in fractions:
            r = _one(root, org, drug, m, fr)
            if r: r["fraction"] = fr; r["extra_peak_mb"] = r["maxrss_mb"] - base; scaling.append(r)
    out = {"pair": f"{org}|{drug}", "note": "single 80/20 random split, 1 thread, median of 3 repeated fits; extra_peak_mb = peak RSS minus a load-only process", "models": res, "scaling": scaling}
    if out_path: json.dump(out, open(out_path, "w"), indent=1)
    return out
