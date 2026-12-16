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
# (5) E4-E6 headline numbers recomputed from raw files with plain pandas/numpy (no project code), compared with results/review3_stats.json
R3 = json.load(open(R + "review3_stats.json")); e5 = {}
Pq = P[(P.seed == 0) & (P.model == "Proposed") & P.split.isin(["TEMPORAL", "NOVEL"])]
def ber(y, pr):
    p_, n_ = (y == 1), (y == 0)
    return 1 - 0.5 * ((pr[p_] == 1).mean() + (pr[n_] == 0).mean()) if p_.any() and n_.any() else np.nan     # balanced error
rows = []
for (o, dr, sp, sid), g in Pq.groupby(["org", "drug", "split", "split_id"]):
    y, pr, pb = g.y.values, g.pred.values, g.prob.values; conf = 1 - np.abs(2 * pb - 1); k = int(np.ceil(0.1 * len(g)))
    keep = np.ones(len(g), bool); keep[np.argsort(-conf, kind="stable")[:k]] = False
    rows.append((o, dr, sp, sid, ber(y, pr), ber(y[keep], pr[keep])))
E4 = pd.DataFrame(rows, columns=["org", "drug", "split", "split_id", "ber_none", "ber_conf"])
pm = E4.groupby(["split", "org", "drug"])[["ber_none", "ber_conf"]].mean().groupby("split").mean()
ref = {(r["split"], r["rule"]): r["mean"] for r in R3["E4_selective_means"] if r["model"] == "Proposed" and r["metric"] == "ber" and r["rule"] in ("NONE", "CONF") and r["coverage"] in (0.9, 1.0)}
out["E4_independent"] = {s_: dict(none=round(float(pm.loc[s_, "ber_none"]), 3), conf90=round(float(pm.loc[s_, "ber_conf"]), 3), file_none=round(ref[(s_, "NONE")], 3), file_conf90=round(ref[(s_, "CONF")], 3)) for s_ in ("NOVEL", "TEMPORAL")}
C5 = pd.read_csv(R + "raw_conformal.csv"); C5 = C5[(C5.variant == "mondrian")]
ok = C5[C5.design == "SIM"].groupby(["org", "drug", "split", "split_id", "model"]).fallback.max().reset_index(); ok = ok[ok.fallback == 0][["org", "drug", "split", "split_id", "model"]]
for des in ("RAND", "SIM"):
    d_ = C5[(C5.design == des) & (C5.model == "LR-A") & (C5.split == "NOVEL")].merge(ok, on=["org", "drug", "split", "split_id", "model"])
    e5[des] = round(float(d_.groupby(["org", "drug", "split_id"]).cov_R.mean().groupby(["org", "drug"]).mean().mean()), 3)
fileE5 = {r["design"]: round(r["mean"], 3) for r in R3["E5_means"] if r["split"] == "NOVEL" and r["model"] == "LR-A" and r["variant"] == "mondrian" and r["metric"] == "cov_R"}
out["E5_independent_LR-A_NOVEL_cov_R"] = dict(recomputed=e5, file={k: fileE5[k] for k in ("RAND", "SIM")})
A6 = pd.read_csv(R + "raw_adapt.csv"); r1 = A6[A6.model == "R1"]
ba6 = {m_: {int(k_): round(float(A6[(A6.model == m_) & (A6.k == k_)].groupby(["org", "drug", "split_id"]).ba.mean().groupby(["org", "drug"]).mean().mean()), 3) for k_ in (0, 10)} for m_ in ("LR-A", "Proposed")}
fileE6 = {(r["model"], r["k"]): round(r["mean"], 3) for r in R3["E6_means"] if r["metric"] == "ba"}
out["E6_independent_ba"] = dict(recomputed=ba6, file={m_: {k_: fileE6[(m_, k_)] for k_ in (0, 10)} for m_ in ("LR-A", "Proposed")}, R1=round(float(r1.groupby(["org", "drug", "split_id"]).ba.mean().groupby(["org", "drug"]).mean().mean()), 3), R1_file=fileE6[("R1", 0)])
json.dump(out, open("independent_recompute.json", "w"), indent=1); print(json.dumps(out, indent=1))
