# Code package: robustness of genome-based AST prediction to unseen resistance alleles and temporal drift

This package reproduces every number, table and figure in the manuscript (`../manuscript/Final_Manuscript.docx`) from a pinned snapshot of public NCBI
Pathogen Detection AMR metadata and the AMRFinderPlus reference catalogue (release 2026-10-29.1). Nothing in the manuscript is typed by hand: the text is a template
(`../manuscript/build/manuscript_text.py`) filled from the machine-generated files in `../results/` by `../manuscript/build/collect_numbers.py`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # pinned versions used for the reported results (Python 3.13)
python -m pytest tests -q                # 25 unit tests, a few seconds
python run_all.py --mode quick           # smoke test: 2 species, <=3 drugs each, reduced replication (minutes; never used for reported numbers)
python run_all.py --mode full            # the pre-registered protocol on all 108 species-drug pairs (see "Run time")
```

`run_all.py` is the only entry point. Its stages run in a fixed order and are idempotent (a stage is skipped when its output exists unless `--force`):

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
| `robust` | label noise, element dropout, training-size, minority down-sampling, BIOPROJECT, LOSO | `raw_robustness.csv` |
| `stats` | confirmatory and exploratory statistics | `statistics.json`, `metrics.json`, `summary_by_split_model.csv` |
| `error` | error taxonomy, novelty-flag triage, per-class gain | `error_analysis.json`, `error_taxonomy.csv`, `flag_triage.csv` |
| `figures`, `tables` | figures and tables | `../figures/`, `../tables/` |

To rebuild the manuscript and supplement after a run: `python ../manuscript/build/build_manuscript.py` (needs `python-docx`; PDF conversion uses LibreOffice).

## Layout

```
config/            default.yaml (pre-registered protocol), quick.yaml (smoke test), drug_rules.yaml (a-priori drug→mechanism table for rule R1), drug_classes.yaml
data/reference/    AMRFinderPlus catalogue files (release 2026-10-29.1)
data/snapshot/     gzip snapshot of the raw Pathogen Detection metadata used for the reported results (+ provenance JSON); restored to data/raw by the `data` stage
experiments/       PROTOCOL.md (frozen before any model was evaluated) and DEVIATIONS.md (append-only log of everything done afterwards)
src/data           fetch (network) and build scripts; the snapshot makes the network unnecessary
src/preprocessing  hierarchy.py (AMRFinderPlus catalogue → allele / hierarchy / class features), features.py (per-species sparse feature store)
src/models         learners.py (masked logistic regression, MLP, wrappers), registry.py (all model definitions)
src/evaluation     splits.py, metrics.py, run_experiments.py, robustness.py, leakage_audit.py, efficiency.py, review_checks.py
src/statistics     analyze.py (confirmatory + exploratory), robust_stats.py, error_analysis.py, review_stats.py
src/visualization  make_figures.py, make_tables.py
tests/             pytest suite (splits never leak groups; masking; hierarchy mapping; metrics; statistics; determinism; review checks)
scripts/           restore_snapshot.py
```

## Reproducibility notes

* **Determinism.** All random seeds are in the configuration. The feature vocabulary is built in sorted order, so results do not depend on Python's string-hash seed
  (`tests/test_determinism.py`; an earlier version did, which is why the reported results come from a re-run — see `experiments/DEVIATIONS.md`, D4). Timing columns (`fit_s`, `pred_s`) are the only
  values expected to differ between runs.
* **Data.** `data/snapshot` pins the exact input. Re-downloading `latest_snps` files (`src/data/fetch_pathogen_detection.py`) will give different, larger data, because Pathogen Detection is updated continuously.
* **Hardware.** Reported on a 4-core CPU, no GPU. Models are CPU-only (scikit-learn, LightGBM, a small PyTorch MLP).
* **Pre-specification.** Hypotheses, inclusion rule, splits, models, metrics and the confirmatory family are in `experiments/PROTOCOL.md` (frozen at commit `da6e317`). Analyses added later are listed in
  `experiments/DEVIATIONS.md` and are labelled exploratory in the manuscript.
* **Environment limits.** Not tested on Windows or macOS or with other Python/package versions. LightGBM and PyTorch results can differ in the last digits across CPU architectures.

## Citation and licence

Data are public (NCBI Pathogen Detection, AMRFinderPlus); respect their terms of use. A licence for the code and a persistent repository identifier have **not yet been chosen** and must be set by the authors before publication.
