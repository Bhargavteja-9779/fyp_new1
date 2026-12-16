# Code package: robustness of genome-based AST prediction to unseen resistance alleles and temporal drift

This package reproduces every number, table and figure in the manuscript (`../manuscript/Final_Manuscript.docx`) from a pinned snapshot of public NCBI
Pathogen Detection AMR metadata and the AMRFinderPlus reference catalogue (release 2026-10-29.1). Nothing in the manuscript is typed by hand: the text is a template
(`../manuscript/build/manuscript_text.py`) filled from the machine-generated files in `../results/` by `../manuscript/build/collect_numbers.py`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # pinned versions used for the reported results (Python 3.13)
python -m pytest tests -q                # 35 unit tests, a few seconds (one is skipped until the `data` stage has built data/processed)
python run_all.py --mode quick           # smoke test: 2 species, <=3 drugs each, reduced replication (minutes; never used for reported numbers)
python run_all.py --mode full            # every stage on all 108 species-drug pairs, writes ../results, ../figures, ../tables (see "Run time")
python run_all.py --mode full --out ../results_rerun   # same, in a new folder, so the committed results are not touched (see "Verify a re-run")
```

`run_all.py` is the only entry point. Its stages run in a fixed order (the order in the table, whatever the order in `--stages`). `--mode full` runs all of them by default; `--mode quick` runs `data,main,robust,stats,error,figures,tables`. `main`, `extra`, `sens`, `review` (negative control), `review2`, `review3` and `robust` skip work whose output already exists unless `--force`; the other stages are recomputed.

| Stage | What it does | Main outputs (`../results/`) |
|---|---|---|
| `data` | restores the raw-data snapshot (`data/snapshot` → `data/raw`) and builds `data/processed` | `data/processed/*.{isolates,labels}.pkl.gz` |
| `main` | all models × RAND / GROUP / TEMPORAL / NOVEL splits, plus ablations | `raw_results.csv`, `predictions.parquet` |
| `extra` | post-hoc rule baseline R1b | rows appended to `raw_results.csv` |
| `sens` | regularisation-strength sweep (post hoc) | rows appended to `raw_results.csv` |
| `audit` | leakage audit (same-cluster / identical-genotype test isolates) | `leakage_audit*.{json,csv}` |
| `eff` | fit-time and memory benchmark (one thread) | `efficiency_benchmark.json` |
| `review` | negative control (shuffled hierarchy), coverage of unseen elements, family-level recall, R1 false-positive families | `raw_negctl.csv`, `coverage_unseen*.{csv,json}`, `family_recall*.csv`, `r1_rule_elements_by_*.csv` |
| `review_stats` | negative-control tests, isolate-weighted and leave-one-species-out sensitivity | `review_checks.json` |
| `review2` | **exploratory, post hoc (DEVIATIONS D5):** E1 baselines tuned by inner cross-validation, E2 whole-family hold-out | `raw_tuned.csv`, `raw_novelfam.csv` |
| `review2_stats` | statistics for E1/E2 and the dose–response analysis E3 | `review2_stats.json` |
| `review3` | **exploratory, pre-specified before running (DEVIATIONS D7):** E4 novelty levels, E5 class-conditional split-conformal prediction, E6 adaptation with k labelled carriers | `novelty_levels.parquet`, `raw_conformal.csv`, `raw_adapt.csv` |
| `review3_stats` | statistics for E4 (selective prediction), E5 and E6 | `review3_stats.json`, `selective_by_split.csv`, `selective_by_pair.csv`, `conformal_by_pair.csv` |
| `robust` | label noise, element dropout, training-size, minority down-sampling, BIOPROJECT, LOSO | `raw_robustness.csv` |
| `stats` | confirmatory and exploratory statistics | `statistics.json`, `metrics.json`, `summary_by_split_model.csv` |
| `error` | error taxonomy, novelty-flag triage, per-class gain | `error_analysis.json`, `error_taxonomy.csv`, `flag_triage.csv` |
| `figures`, `tables` | figures and tables | `../figures/`, `../tables/` |

To rebuild the manuscript and supplement after a run: `python ../manuscript/build/build_manuscript.py` (needs `python-docx`; PDF conversion uses LibreOffice).
The three display equations are native Word equations (Office Math) stored in `manuscript/build/equations.json` (regenerate with `make_equations.py`, which needs `pandoc`). A LibreOffice installation
without its Math module does not draw them, so the PDF is converted from a variant of the same DOCX whose equations are typeset as text: `python ../manuscript/build/build_manuscript.py --pdf-variant DIR`, then
`soffice --headless --convert-to pdf DIR/Final_Manuscript.docx`. Word shows the native equations.

## Layout

```
config/            default.yaml (pre-registered protocol), quick.yaml (smoke test), drug_rules.yaml (a-priori drug→mechanism table for rule R1), drug_classes.yaml
data/reference/    AMRFinderPlus catalogue files (release 2026-10-29.1)
data/snapshot/     gzip snapshot of the raw Pathogen Detection metadata used for the reported results (+ provenance JSON); restored to data/raw by the `data` stage
experiments/       PROTOCOL.md (frozen before any model was evaluated) and DEVIATIONS.md (append-only log of everything done afterwards)
src/data           fetch (network) and build scripts; the snapshot makes the network unnecessary
src/preprocessing  hierarchy.py (AMRFinderPlus catalogue → allele / hierarchy / class features), features.py (per-species sparse feature store)
src/models         learners.py (masked logistic regression, MLP, wrappers), registry.py (all model definitions)
src/evaluation     splits.py, metrics.py, run_experiments.py, robustness.py, leakage_audit.py, efficiency.py, review_checks.py, review2.py, review3.py
src/statistics     analyze.py (confirmatory + exploratory), robust_stats.py, error_analysis.py, review_stats.py, review2_stats.py, review3_stats.py
src/visualization  make_figures.py, make_tables.py
tests/             pytest suite (splits never leak groups; masking; hierarchy mapping; metrics; statistics; determinism; review checks)
scripts/           restore_snapshot.py, compare_results.py (compare two raw_results.csv files ignoring timing columns)
```

## Reproducibility notes

* **Determinism.** All random seeds are in the configuration. The feature vocabulary and the element-dropout perturbation visit elements in sorted order, so results do not depend on Python's string-hash seed
  (`tests/test_determinism.py`; two earlier versions did, which is why the main results come from a re-run and the robustness stage was re-run again — see `experiments/DEVIATIONS.md`, D4 and D6). Timing columns (`fit_s`, `pred_s`) are the only
  values expected to differ between runs.
* **Data.** `data/snapshot` pins the exact input. Re-downloading `latest_snps` files (`src/data/fetch_pathogen_detection.py`) will give different, larger data, because Pathogen Detection is updated continuously.
* **Hardware.** Reported on a 4-core CPU, no GPU. Models are CPU-only (scikit-learn, LightGBM, a small PyTorch MLP).
* **Pre-specification.** Hypotheses, inclusion rule, splits, models, metrics and the confirmatory family are in `experiments/PROTOCOL.md` (frozen at commit `da6e317`). Analyses added later are listed in
  `experiments/DEVIATIONS.md` and are labelled exploratory in the manuscript.
* **Environment limits.** Not tested on Windows or macOS or with other Python/package versions. LightGBM and PyTorch results can differ in the last digits across CPU architectures.

## Run time

Wall-clock times of the reported run (4-core CPU, no GPU, Python 3.13; stage times are approximate and come from the session logs in `../results/experiment_logs/`):

| Stage | Time |
|---|---|
| `data` | about 15 s (restore snapshot and build `data/processed`; measured in a fresh clone) |
| `main` | 1,668 s (28 min) for 43,638 result rows |
| `extra`, `sens` | about 0.5 min and 8 min |
| `audit`, `eff` | about 1 min each |
| `review`, `review_stats` | about 4 min |
| `review2`, `review2_stats` | about 10.5 min together (E1 tuned baselines, E2 whole-family hold-out) |
| `review3`, `review3_stats` | 383 s (about 6.4 min) together in a fresh clone (E4 novelty levels and abstention, E5 conformal prediction, E6 adaptation) |
| `robust` | 367-402 s (about 6-7 min) |
| `stats` | about 6 min |
| `error`, `figures`, `tables` | under 1 min together |
| **All stages** | **about 70–74 min** (63–67 min measured without the two `review3` stages: 3,804 s and 4,006 s in two fresh-clone re-runs; the `review3` stages were measured separately, 383 s) |

`python run_all.py --mode quick` (two species, reduced replication, no `extra`/`sens`/review stages) finishes in about two minutes (137 s measured in a fresh clone). It is a smoke test and is never used for reported numbers.

## Verify a re-run

The committed `../results/` already holds the reported output, so a plain `python run_all.py --mode full` skips the expensive stages. To test that the code reproduces the reported numbers, run the stages in a new folder and compare:

```bash
python run_all.py --mode full --stages data,main --out ../results_rerun    # about 30 min; figures and tables (if requested) go to ../results_rerun/
python scripts/compare_results.py ../results/raw_results.csv ../results_rerun/raw_results.csv
```

To compare every result file (CSV and JSON, timing columns skipped) rather than only `raw_results.csv`, run
`python ../REVIEW/evidence/compare_run_dirs.py ../results ../results_rerun` after a complete re-run (`python run_all.py --mode full --out ../results_rerun`, about 67 min); `--only NAME ...` restricts it to named files.

`compare_results.py` matches rows on organism, drug, split, split id, model and seed, ignores the timing columns and prints `REPRODUCED` when every other value agrees to 1e-9. For a quicker check of three species–drug pairs
(about 2 min) use `python ../REVIEW/evidence/reproduce_pair.py .` after the `data` stage. Both checks, and a complete re-run of all stages compared with `compare_run_dirs.py` (26 of 26 files identical; the `review3` stages were re-run separately, 6 of 6 files identical), were run in fresh clones under different `PYTHONHASHSEED` values (see `../REVIEW/final_audit.md`).

## Citation and licence

Data are public (NCBI Pathogen Detection, AMRFinderPlus); respect their terms of use. A licence for the code and a persistent repository identifier have **not yet been chosen** and must be set by the authors before publication.
