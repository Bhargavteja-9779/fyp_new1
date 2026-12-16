"""Review 11 sensitivity (descriptive, not part of the pipeline): how often does the finite-sample rule 'a class with fewer than 9 calibration isolates is always included'
(threshold = infinity, so coverage of that class is 1 by construction) apply in E5, and do the Proposed model's pair-level coverage contrasts change when those pair-splits are dropped?
Plain pandas/numpy; independent bootstrap implementation (species-clustered percentile interval of the mean paired difference, 4,000 resamples, seed 20261216)."""
import json, pathlib
import numpy as np, pandas as pd
R = pathlib.Path(__file__).resolve().parents[2] / "results"
c = pd.read_csv(R / "raw_conformal.csv"); c = c[c.variant == "mondrian"].copy(); c["inf"] = (c.n_cal_R < 9) | (c.n_cal_S < 9)
out = {"share_pair_splits_with_infinite_threshold": {f"{s}/{d}/{m}": round(float(g.inf.mean()), 3) for (s, d, m), g in c.groupby(["split", "design", "model"])}}
rng = np.random.default_rng(20261216)
def boot(x, orgs):
    u = np.unique(orgs); idx = {o: np.where(orgs == o)[0] for o in u}; b = []
    for _ in range(4000):
        pick = np.concatenate([rng.choice(idx[o], len(idx[o])) for o in rng.choice(u, len(u))]); b.append(x[pick].mean())
    return [round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4)]
def contrast(split, model, a, b, drop):
    d = c[(c.split == split) & (c.model == model)]
    if drop:
        bad = d[d.inf].groupby(["org", "drug", "split_id"]).size().index; d = d[~d.set_index(["org", "drug", "split_id"]).index.isin(bad)]
    p = d.pivot_table(index=["org", "drug", "split_id"], columns="design", values="cov_R")
    p = p.dropna(subset=[a, b]); fb = d[d.design == "SIM"].groupby(["org", "drug", "split_id"]).fallback.max() if "SIM" in (a, b) else None
    if fb is not None: p = p[fb.reindex(p.index).fillna(1).values == 0]
    p = (p[a] - p[b]).groupby(["org", "drug"]).mean()
    orgs = np.array([i[0] for i in p.index]); x = p.values
    return dict(n_pairs=int(len(x)), mean_diff=round(float(x.mean()), 4), ci=boot(x, orgs))
for drop in (False, True):
    key = "dropping_infinite_threshold_pair_splits" if drop else "all_matched_pair_splits"
    out[key] = {"NOVEL SIM-RAND Proposed": contrast("NOVEL", "Proposed", "SIM", "RAND", drop), "NOVEL SIM-RAND LR-A": contrast("NOVEL", "LR-A", "SIM", "RAND", drop),
                "TEMPORAL LAST-RAND Proposed": contrast("TEMPORAL", "Proposed", "LAST", "RAND", drop)}
json.dump(out, open(pathlib.Path(__file__).with_name("conformal_infinite_threshold.json"), "w"), indent=1); print(json.dumps(out, indent=1))
