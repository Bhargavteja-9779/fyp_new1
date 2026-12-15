#!/bin/bash
# Phase 35 verification of the D6 fix: fresh clone, different PYTHONHASHSEED, robustness + robustness-statistics stages only
export PYTHONHASHSEED=909
R=/tmp/claude-0/s/420053616710/scratchpad/repro
rm -rf $R/clone5; cd $R
echo "=== clone ($(date +%T))"; git clone -q --branch claude/quirky-brahmagupta-1hh70e --single-branch "$(git -C /home/user/fyp_new1 remote get-url origin)" clone5; echo "clone rc=$?"
cd clone5/Target_Journal_Submission/code; git log --oneline | head -1
echo "=== data ($(date +%T))"; S=$(date +%s); python run_all.py --mode full --stages data 2>&1 | tail -2 | cut -c1-200; echo "data secs=$(( $(date +%s)-S ))"
echo "=== pytest ($(date +%T))"; S=$(date +%s); python -m pytest -q 2>&1 | tail -2; echo "secs=$(( $(date +%s)-S ))"
echo "=== robust+stats ($(date +%T))"; S=$(date +%s); mkdir -p ../results_rerun2; cp ../results/raw_results.csv ../results_rerun2/
python run_all.py --mode full --stages robust,stats --out ../results_rerun2 --force 2>&1 | tail -3 | cut -c1-200; echo "robust rc=$? secs=$(( $(date +%s)-S ))"
echo "=== compare ($(date +%T))"
python ../REVIEW/evidence/compare_run_dirs.py ../results ../results_rerun2 --only raw_robustness.csv robustness_summary.csv robustness_summary.json --json-out $R/compare_d6_verify.json; echo "compare rc=$?"
echo "EXIT"
