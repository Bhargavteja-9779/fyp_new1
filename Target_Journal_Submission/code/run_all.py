#!/usr/bin/env python
"""Single entry point.  python run_all.py --mode quick|full [--stages main,robust,stats,figures,tables] [--out DIR]

Default stages: quick = data,main,robust,stats,error,figures,tables; full = ALL_STAGES (every stage that feeds a number in the manuscript).
With --out DIR the figures and tables are written to DIR/figures and DIR/tables, so a re-run in a new folder never overwrites the committed results.

Stage "data" restores the pinned raw-data snapshot (data/snapshot -> data/raw) and builds data/processed when missing.
quick : two species, <=3 pairs each, reduced replication (minutes; smoke test only, never used for reported numbers)
full  : the pre-registered protocol (config/default.yaml) on all eligible species-drug pairs.
Stages are idempotent: a stage is skipped when its output already exists unless --force is given.
"""
import argparse, json, pathlib, sys, time, platform
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

ALL_STAGES = "data,main,extra,sens,audit,eff,review,review_stats,review2,review2_stats,review3,review3_stats,robust,stats,error,figures,tables"
QUICK_STAGES = "data,main,robust,stats,error,figures,tables"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--stages", default=None, help="comma-separated; default depends on --mode (see module docstring)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--n_jobs", type=int, default=None)
    a = ap.parse_args()
    from src.evaluation.run_experiments import load_cfg, run_all
    from src.utils.device import describe_hardware
    cfg = load_cfg(ROOT / "config" / ("quick.yaml" if a.mode == "quick" else "default.yaml"))
    if a.n_jobs: cfg["n_jobs"] = a.n_jobs
    out = pathlib.Path(a.out) if a.out else (ROOT.parent / "results" if a.mode == "full" else ROOT / "results_quick")
    (out / "experiment_logs").mkdir(parents=True, exist_ok=True)
    logf = open(out / "experiment_logs" / f"run_{a.mode}_{time.strftime('%Y%m%d_%H%M%S')}.log", "a")
    def log(*s):
        m = " ".join(str(x) for x in s); print(m, flush=True); logf.write(m + "\n"); logf.flush()
    log("mode", a.mode, "| python", platform.python_version(), "| hardware:", describe_hardware())
    stages = (a.stages or (ALL_STAGES if a.mode == "full" else QUICK_STAGES)).split(",")
    figdir = out / "figures" if a.out else ROOT.parent / ("figures" if a.mode == "full" else "figures_quick")
    tabdir = out / "tables" if a.out else ROOT.parent / ("tables" if a.mode == "full" else "tables_quick")
    import os; os.chdir(ROOT)
    if "data" in stages:
        import subprocess
        from src.data.build_dataset import build as build_dataset
        raw, proc = ROOT / "data" / "raw", ROOT / "data" / "processed"
        if not any(raw.glob("*.ast.tsv")):
            log("restoring raw-data snapshot"); subprocess.run([sys.executable, str(ROOT / "scripts" / "restore_snapshot.py")], check=True)
        for org in cfg["organisms"]:
            if a.force or not (proc / f"{org}.isolates.pkl.gz").exists():
                log("building processed data:", json.dumps(build_dataset(org, str(raw), str(proc))))
    if "main" in stages and (a.force or not (out / "raw_results.csv").exists()):
        run_all(cfg, out, log=log)
    if "main_fix" in stages:
        from src.evaluation.run_experiments import rerun_pairs
        from src.preprocessing.features import get_store
        from src.evaluation.run_experiments import eligible_pairs
        fix = [(o, "trimethoprim") for o in cfg["organisms"] if "trimethoprim" in eligible_pairs(get_store(o, "data/processed", "data/reference"), cfg["inclusion"])]
        log("main_fix pairs:", fix); rerun_pairs(cfg, out, fix, log=log)
    if "extra" in stages:
        from src.evaluation.run_experiments import run_extra
        run_extra(cfg, out, ["R1b"], log=log)
    if "sens" in stages:
        from src.evaluation.run_experiments import run_extra
        from src.models.registry import C_MODELS
        run_extra(cfg, out, C_MODELS, log=log)
    if "audit" in stages:
        from src.evaluation.leakage_audit import run_leakage_audit
        run_leakage_audit(cfg, out, log=log)
    if "eff" in stages:
        from src.evaluation.efficiency import run as run_eff
        run_eff(out_path=out / "efficiency_benchmark.json", log=log)
    if "review" in stages:
        from src.evaluation.review_checks import run_negative_control, run_coverage, run_family_recall, run_r1_false_positive_elements
        if a.force or not (out / "raw_negctl.csv").exists(): run_negative_control(cfg, out, log=log)
        run_coverage(cfg, out, log=log); run_family_recall(cfg, out, log=log); run_r1_false_positive_elements(cfg, out, log=log)
    if "review_stats" in stages:
        from src.statistics.review_stats import run_review_stats
        run_review_stats(out, log=log)
    if "review2" in stages:
        from src.evaluation.review2 import run_tuned, run_novelfam
        if a.force or not (out / "raw_tuned.csv").exists(): run_tuned(cfg, out, log=log)
        if a.force or not (out / "raw_novelfam.csv").exists(): run_novelfam(cfg, out, log=log)
    if "review2_stats" in stages:
        from src.statistics.review2_stats import run_review2_stats
        run_review2_stats(out, log=log)
    if "review3" in stages:
        from src.evaluation.review3 import run_review3
        run_review3(cfg, out, force=a.force, log=log)
    if "review3_stats" in stages:
        from src.statistics.review3_stats import run_review3_stats
        run_review3_stats(out, log=log)
    if "robust" in stages:
        from src.evaluation.robustness import run_robustness
        run_robustness(cfg, out, force=a.force, log=log)
    if "stats" in stages:
        from src.statistics.analyze import run_statistics
        run_statistics(cfg, out, log=log)
        from src.statistics.robust_stats import run_robust_stats
        if (out / "raw_robustness.csv").exists(): run_robust_stats(out, log=log)
    if "error" in stages:
        from src.statistics.error_analysis import run_error_analysis
        run_error_analysis(out, log=log)
    if "figures" in stages:
        from src.visualization.make_figures import make_figures
        make_figures(out, figdir, log=log)
    if "tables" in stages:
        from src.visualization.make_tables import make_tables
        make_tables(out, tabdir, log=log)
    log("finished", a.mode)

if __name__ == "__main__":
    main()
