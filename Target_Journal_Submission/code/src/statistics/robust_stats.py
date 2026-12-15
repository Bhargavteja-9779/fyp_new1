"""Summaries and paired tests for the exploratory robustness / shift experiments (raw_robustness.csv)."""
import json, pathlib
import numpy as np, pandas as pd
from scipy import stats
from .analyze import bh, cluster_boot_mean, paired_compare, _clean

MODELS = ["R1", "LR-A", "GBT-A", "Proposed"]

def run_robust_stats(out_dir, log=print):
    out = pathlib.Path(out_dir); rb = pd.read_csv(out / "raw_robustness.csv"); df = pd.read_csv(out / "raw_results.csv")
    species_of = {(o, d): o for o, d in rb[["org", "drug"]].drop_duplicates().itertuples(index=False)}
    base = {s: df[(df.split == s) & df.model.isin(MODELS)].groupby(["org", "drug", "split_id", "model"]).ba.mean().groupby(["org", "drug", "model"]).mean().unstack() for s in ["GROUP", "TEMPORAL"]}
    rows = []
    for (exp, split, level), g in rb.groupby(["experiment", "split", "level"], dropna=False):
        if exp in ("bioproject", "loso"): continue
        pt = g.groupby(["org", "drug", "model"]).ba.mean().unstack()
        rows.append((exp, split, level, pt))
    for exp in ("bioproject", "loso"):
        g = rb[rb.experiment == exp]
        if g.empty: continue
        pt = g.groupby(["org", "drug", "model"]).ba.mean().unstack(); rows.append((exp, exp.upper(), "all", pt))
    res = []
    for exp, split, level, pt in rows:
        rec = dict(experiment=exp, split=split, level=str(level), n_pairs=int(len(pt)))
        for m in MODELS:
            if m not in pt.columns: continue
            v = pt[m].dropna(); mean, lo, hi, n = cluster_boot_mean(v.values, [i[0] for i in v.index], n_boot=1000)
            rec[f"ba_{m}"] = mean; rec[f"lo_{m}"] = lo; rec[f"hi_{m}"] = hi
            if split in base:
                b = base[split][m].reindex(pt.index); rec[f"delta_vs_unperturbed_{m}"] = float((pt[m] - b).mean())
        for comp in ["LR-A", "GBT-A", "R1"]:
            if comp in pt.columns and "Proposed" in pt.columns:
                r = paired_compare(pt["Proposed"], pt[comp], species_of, label=f"Proposed vs {comp}", n_boot=1000)
                rec[f"diff_vs_{comp}"] = r["mean_diff"]; rec[f"p_vs_{comp}"] = r.get("wilcoxon_p"); rec[f"wtl_vs_{comp}"] = f"{r['wins']}/{r['ties']}/{r['losses']}"
        res.append(rec)
    r = pd.DataFrame(res)
    for comp in ["LR-A", "GBT-A", "R1"]:
        col = f"p_vs_{comp}"
        if col in r: r[f"p_bh_vs_{comp}"] = bh(np.nan_to_num(r[col].values.astype(float), nan=1.0))
    r.to_csv(out / "robustness_summary.csv", index=False)
    json.dump(_clean(r.to_dict("records")), open(out / "robustness_summary.json", "w"), indent=1, allow_nan=False)
    log("robustness summary:", len(r), "rows"); return r
