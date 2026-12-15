"""Compare two per-split result tables (e.g. a fresh re-run against the committed results).

    python scripts/compare_results.py ../results/raw_results.csv ../results_rerun/raw_results.csv [--tol 1e-9]

Rows are matched on (org, drug, split, split_id, model, seed).  Timing columns (fit_s, pred_s) are ignored; every other numeric column must agree
to within --tol.  Exit status 0 = reproduced, 1 = mismatch.  Rows present in only one file are reported (a re-run that used fewer stages has fewer rows).
"""
import argparse, sys
import numpy as np, pandas as pd

KEYS = ["org", "drug", "split", "split_id", "model", "seed"]
SKIP = {"fit_s", "pred_s"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("new"); ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--models", default=None, help="comma-separated: compare only these models (default: models present in both files)")
    a = ap.parse_args()
    ref, new = pd.read_csv(a.ref), pd.read_csv(a.new)
    models = set(a.models.split(",")) if a.models else set(ref.model) & set(new.model)
    ref, new = ref[ref.model.isin(models)], new[new.model.isin(models)]
    m = ref.merge(new, on=KEYS, how="outer", suffixes=("_ref", "_new"), indicator=True)
    both = m[m["_merge"] == "both"]
    n_ref_only, n_new_only = int((m["_merge"] == "left_only").sum()), int((m["_merge"] == "right_only").sum())
    worst, worst_col, ncol = 0.0, "", 0
    for c in ref.columns:
        if c in KEYS or c in SKIP: continue
        x, y = both[c + "_ref"].astype(float), both[c + "_new"].astype(float)
        if (x.isna() ^ y.isna()).any(): worst, worst_col = max(worst, 1.0), c
        d = (x - y).abs()[~(x.isna() & y.isna())]; ncol += 1
        if len(d) and float(d.max()) > worst: worst, worst_col = float(d.max()), c
    print(f"models compared: {len(models)} | rows compared: {len(both):,} | only in reference: {n_ref_only:,} | only in re-run: {n_new_only:,} | columns: {ncol} | max abs difference: {worst:.3e} ({worst_col or '-'})")
    ok = len(both) > 0 and n_ref_only == 0 and n_new_only == 0 and worst <= a.tol
    print("REPRODUCED" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
