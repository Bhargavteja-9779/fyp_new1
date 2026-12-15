"""Run 1 (feature order depended on the Python hash seed; kept for comparison) versus run 2 (deterministic; primary).  See experiments/DEVIATIONS.md D4.
Run 2 differs from run 1 only in which alleles were withheld in the unseen-allele draws and in tiny numerical effects of column order on stochastic learners."""
import json, pathlib
import numpy as np, pandas as pd

TJS = pathlib.Path(__file__).resolve().parents[2]; RES = TJS / "results"; R1 = RES / "run1_hash_order_comparison"
MODELS = ["R1", "LR-A", "GBT-A", "LR-H", "Proposed"]; SPLITS = ["RAND", "GROUP", "TEMPORAL", "NOVEL"]

def pair_means(df, split, models):
    d = df[(df.split == split) & df.model.isin(models)].groupby(["org", "drug", "split_id", "model"], as_index=False).ba.mean()
    return d.groupby(["org", "drug", "model"], as_index=False).ba.mean().pivot(index=["org", "drug"], columns="model", values="ba")

def compute():
    a = pd.read_csv(R1 / "raw_results.csv.gz", usecols=["org", "drug", "split", "split_id", "model", "ba"])
    b = pd.read_csv(RES / "raw_results.csv", usecols=["org", "drug", "split", "split_id", "model", "ba"])
    rows = []; keys = {}
    for sp in SPLITS:
        pa, pb = pair_means(a, sp, MODELS), pair_means(b, sp, MODELS)
        for m in MODELS:
            if m not in pa or m not in pb: continue
            rows.append(dict(regime=sp, model=m, run1=float(pa[m].mean()), run2=float(pb[m].mean()), difference=float(pb[m].mean() - pa[m].mean()), n_pairs_run1=int(pa[m].notna().sum()), n_pairs_run2=int(pb[m].notna().sum())))
        if sp in ("NOVEL", "TEMPORAL"):
            da, db = (pa["Proposed"] - pa["LR-A"]).dropna(), (pb["Proposed"] - pb["LR-A"]).dropna(); idx = da.index.intersection(db.index)
            keys[f"rr_{sp}_corr"] = float(np.corrcoef(da[idx], db[idx])[0, 1]); keys[f"rr_{sp}_npairs_common"] = int(len(idx))
            keys[f"rr_{sp}_maxabs_pair_change"] = float(((pb["Proposed"] - pb["LR-A"]) - (pa["Proposed"] - pa["LR-A"])).abs().max())
    A = pd.DataFrame(rows)
    keys["rr_max_abs_mean_ba_change_nonnovel"] = float(A[A.regime != "NOVEL"].difference.abs().max()); keys["rr_max_abs_mean_ba_change_novel"] = float(A[A.regime == "NOVEL"].difference.abs().max())
    S1 = json.load(open(R1 / "statistics.json")); S2 = json.load(open(RES / "statistics.json"))
    c1 = {(r["hypothesis"], r["comparator"]): r for r in S1["confirmatory"]}; c2 = {(r["hypothesis"], r["comparator"]): r for r in S2["confirmatory"]}
    C = []
    for k in sorted(c1):
        r1, r2 = c1[k], c2[k]
        C.append(dict(hypothesis=k[0], comparator=k[1], hl_run1=r1["hl"], lo_run1=r1["hl_lo"], hi_run1=r1["hl_hi"], holm_p_run1=r1["wilcoxon_p_holm"], hl_run2=r2["hl"], lo_run2=r2["hl_lo"], hi_run2=r2["hl_hi"], holm_p_run2=r2["wilcoxon_p_holm"]))
    C = pd.DataFrame(C)
    return A, C, keys

if __name__ == "__main__":
    A, C, k = compute(); print(A.round(4).to_string()); print(C.round(4).to_string()); print(k)
