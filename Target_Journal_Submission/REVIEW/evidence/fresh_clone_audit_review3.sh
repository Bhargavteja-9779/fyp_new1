#!/bin/bash
# Phase 35, round 7: reproducibility of the novelty-extension stages (E4-E6).  Fresh clone of the pushed branch, a different PYTHONHASHSEED from the original run (11),
# stages review3 + review3_stats into a new folder, then comparison with the committed results.  Inputs copied from the clone's own committed results: raw_results.csv, predictions.parquet.
export PYTHONHASHSEED=4242
R=/tmp/claude-0/s/420053616710/scratchpad/repro
rm -rf $R/clone7; cd $R
echo "=== clone ($(date +%T))"; git clone -q --branch claude/quirky-brahmagupta-1hh70e --single-branch "$(git -C /home/user/fyp_new1 remote get-url origin)" clone7; echo "clone rc=$?"
cd clone7/Target_Journal_Submission/code; git log --oneline | head -1
echo "=== data ($(date +%T))"; S=$(date +%s); python run_all.py --mode full --stages data 2>&1 | tail -2 | cut -c1-200; echo "data secs=$(( $(date +%s)-S ))"
echo "=== pytest ($(date +%T))"; S=$(date +%s); python -m pytest -q 2>&1 | tail -2; echo "secs=$(( $(date +%s)-S ))"
echo "=== review3 + review3_stats ($(date +%T))"; S=$(date +%s); mkdir -p ../results_rerun3; cp ../results/raw_results.csv ../results/predictions.parquet ../results_rerun3/
python run_all.py --mode full --stages review3,review3_stats --out ../results_rerun3 --force 2>&1 | tail -4 | cut -c1-200; echo "review3 rc=$? secs=$(( $(date +%s)-S ))"
echo "=== compare ($(date +%T))"
python ../REVIEW/evidence/compare_run_dirs.py ../results ../results_rerun3 --only raw_conformal.csv raw_adapt.csv selective_by_split.csv selective_by_pair.csv conformal_by_pair.csv review3_stats.json --json-out $R/compare_review3.json; echo "compare rc=$?"
python - <<'PY'
import pandas as pd
a = pd.read_parquet("../results/novelty_levels.parquet"); b = pd.read_parquet("../results_rerun3/novelty_levels.parquet")
key = [c for c in a.columns if a[c].dtype == object or str(a[c].dtype).startswith(("int", "category"))]
a = a.sort_values(list(a.columns)).reset_index(drop=True); b = b.sort_values(list(b.columns)).reset_index(drop=True)
pd.testing.assert_frame_equal(a, b, check_exact=False, atol=1e-9); print("novelty_levels.parquet identical (rows:", len(a), ")")
PY
echo "EXIT"
