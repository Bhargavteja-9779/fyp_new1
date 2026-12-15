"""Review round 2 (statistician): independent re-computation of headline numbers from raw files, without importing the project's statistics code.
(1) pair-level mean BA per model and regime; (2) Wilcoxon + Hodges-Lehmann for H1/H2 vs LR-A; (3) species-clustered bootstrap CI with an independent
implementation and a different seed; (4) BA recomputed from stored per-isolate predictions vs the BA stored in raw_results.csv."""
import json, sys
import numpy as np, pandas as pd
from scipy import stats
R = "../../results/"
df = pd.read_csv(R + "raw_results.csv")
def pair_means(split, model):
    d = df[(df.split == split) & (df.model == model)]
    return d.groupby(["org", "drug", "split_id"]).ba.mean().groupby(["org", "drug"]).mean()
out = {}
for split in ["RAND", "GROUP", "TEMPORAL", "NOVEL"]:
    for model in ["Proposed", "LR-A", "R1"]:
        out[f"mean_ba_{model}_{split}"] = round(float(pair_means(split, model).mean()), 3)
def walsh(d):
    i, j = np.triu_indices(len(d)); return float(np.median((d[i] + d[j]) / 2))
rng = np.random.default_rng(987654321)
for split in ["NOVEL", "TEMPORAL"]:
    a, b = pair_means(split, "Proposed"), pair_means(split, "LR-A"); m = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna(); d = (m.a - m.b).values
    orgs = np.array([i[0] for i in m.index]); u = np.unique(orgs)
    bs = []
    for _ in range(4000):
        pick = []
        for o in rng.choice(u, len(u)):
            ix = np.where(orgs == o)[0]; pick += list(rng.choice(ix, len(ix)))
        bs.append(walsh(d[pick]))
    out[f"H_{split}"] = dict(n=len(d), hl=round(walsh(d), 4), ci=[round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
                             wilcoxon_p=float(stats.wilcoxon(d).pvalue), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
# (4) BA from predictions
P = pd.read_parquet(R + "predictions.parquet"); chk = []
for (o, dr, sp, sid, mo), g in P[P.model.isin(["Proposed", "LR-A"]) & (P.seed == 0)].groupby(["org", "drug", "split", "split_id", "model"]):
    tp = ((g.y == 1) & (g.pred == 1)).sum(); fn = ((g.y == 1) & (g.pred == 0)).sum(); tn = ((g.y == 0) & (g.pred == 0)).sum(); fp = ((g.y == 0) & (g.pred == 1)).sum()
    ba = 0.5 * (tp / max(tp + fn, 1) + tn / max(tn + fp, 1)); chk.append((o, dr, sp, sid, mo, ba))
    if len(chk) >= 4000: break
C = pd.DataFrame(chk, columns=["org", "drug", "split", "split_id", "model", "ba_pred"])
M = df[(df.seed == 0)].drop_duplicates(["org", "drug", "split", "split_id", "model"])[["org", "drug", "split", "split_id", "model", "ba"]]
J = C.merge(M, on=["org", "drug", "split", "split_id", "model"])
out["ba_from_predictions_vs_raw"] = dict(n_compared=int(len(J)), max_abs_diff=float((J.ba_pred - J.ba).abs().max()))
json.dump(out, open("independent_recompute.json", "w"), indent=1); print(json.dumps(out, indent=1))
