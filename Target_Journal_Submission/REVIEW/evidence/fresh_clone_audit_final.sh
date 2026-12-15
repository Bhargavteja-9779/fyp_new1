#!/bin/bash
# Final end-to-end re-run: fresh clone of the final commit, all stages, a hash seed not used before
export PYTHONHASHSEED=31337
R=/tmp/claude-0/s/420053616710/scratchpad/repro
rm -rf $R/clone6; cd $R
echo "=== clone ($(date +%T))"; git clone -q --branch claude/quirky-brahmagupta-1hh70e --single-branch "$(git -C /home/user/fyp_new1 remote get-url origin)" clone6; echo "clone rc=$?"
cd clone6/Target_Journal_Submission/code; git log --oneline | head -1
echo "=== data ($(date +%T))"; python run_all.py --mode full --stages data 2>&1 | tail -1 | cut -c1-100
echo "=== pytest ($(date +%T))"; python -m pytest -q 2>&1 | tail -1
echo "=== full re-run, all stages ($(date +%T))"; S=$(date +%s); python run_all.py --mode full --out ../results_rerun > $R/audit6_full.log 2>&1; echo "full rc=$? secs=$(( $(date +%s)-S ))"
echo "=== compare_results ($(date +%T))"; python scripts/compare_results.py ../results/raw_results.csv ../results_rerun/raw_results.csv | tail -2
echo "=== compare_run_dirs ($(date +%T))"; python ../REVIEW/evidence/compare_run_dirs.py ../results ../results_rerun --json-out $R/compare_final_full_rerun.json; echo "compare rc=$?"
echo "EXIT"
