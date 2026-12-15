"""Reproducibility check (review round 6).  Re-run the full protocol for a few species-drug pairs from the pinned data snapshot in the CURRENT checkout
and compare every deterministic metric with results/raw_results.csv.  Usage:  python reproduce_pair.py <code_dir>  (run after `python run_all.py --mode quick`
or the `data` stage has built data/processed).  Timing columns (fit_s, pred_s) are excluded; all else must match to 1e-9."""
import sys, pathlib, json, numpy as np, pandas as pd, yaml
code = pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0, str(code)); import os; os.chdir(code)
from src.evaluation.run_experiments import load_cfg, run_pair
cfg = load_cfg(code / "config" / "default.yaml"); rules = yaml.safe_load(open("config/drug_rules.yaml"))
ref = pd.read_csv(code.parent / "results" / "raw_results.csv")
PAIRS = [("Neisseria_gonorrhoeae", "ciprofloxacin"), ("Pseudomonas_aeruginosa", "ciprofloxacin"), ("Staphylococcus_aureus", "erythromycin")]
avail = set(map(tuple, ref[["org", "drug"]].drop_duplicates().values))
PAIRS = [p for p in PAIRS if p in avail] or sorted(avail)[:3]
skip = {"fit_s", "pred_s"}; report = []
for org, drug in PAIRS:
    rows, _ = run_pair(org, drug, cfg, "data/processed", "data/reference", rules, True)
    new = pd.DataFrame(rows); old = ref[(ref.org == org) & (ref.drug == drug)]
    keys = ["split", "split_id", "model", "seed"]
    m = old.merge(new, on=keys, suffixes=("_old", "_new"), how="outer", indicator=True)
    n_new_only = int((m["_merge"] == "right_only").sum()); n_old_only = int((m["_merge"] == "left_only").sum()); both = m[m["_merge"] == "both"]
    old_only_models = sorted(set(m.loc[m["_merge"] == "left_only", "model"]))   # rows written by separate stages (extra/sens), not by run_pair
    worst = 0.0; ncol = 0
    for c in old.columns:
        if c in keys + ["org", "drug"] or c in skip: continue
        a, b = both[c + "_old"].astype(float), both[c + "_new"].astype(float)
        both_nan = a.isna() & b.isna(); d = (a - b).abs()[~both_nan]; ncol += 1
        if len(d): worst = max(worst, float(np.nanmax(d.values)) if d.notna().any() else 0.0)
        if (a.isna() ^ b.isna()).any(): worst = max(worst, 1.0)
    report.append(dict(org=org, drug=drug, rows_old=len(old), rows_new=len(new), rows_compared=len(both), rows_new_not_in_reference=n_new_only, rows_reference_from_other_stages=n_old_only, other_stage_models=old_only_models, columns_compared=ncol, max_abs_diff=worst))
    print(report[-1], flush=True)
json.dump(report, open(pathlib.Path(__file__).with_name("reproduce_pair.json"), "w"), indent=1)
ok = all(r["rows_new_not_in_reference"] == 0 and r["rows_compared"] > 0 and r["max_abs_diff"] < 1e-9 for r in report); print("REPRODUCED" if ok else "MISMATCH")
