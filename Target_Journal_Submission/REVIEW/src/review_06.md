# Review 06 — Reviewer #6: computational complexity, latency, memory, energy, scalability, deployment feasibility (round 6)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2.

**Reviewer stance.** A bioinformatics-infrastructure reviewer who has to decide whether a public-health laboratory could run this in routine surveillance. Does not accept "it is logistic regression, so it is cheap" without measurements, and asks what was *not* measured.

**Material reviewed.** `src/evaluation/efficiency.py`, `results/efficiency_benchmark.json`, Supplementary Tables S6A/S6B, the run logs (`results/experiment_logs/`), the Results paragraph on cost.

**Verdict: MINOR REVISION (after changes).** The cost claims were based on a single fit of a single pair; they now rest on repeated fits, a training-size sweep and a stated measurement resolution. Energy was not measured and the paper no longer implies otherwise.

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | MODERATE | **Single-fit timing.** One timing of one pair is noise-dominated (the first draft reported 0.03 s vs 0.2 s with no repeat) | FIXED — median of three fits per model, run in fresh subprocesses (peak resident memory is attributable to one model); results: LR-A {{eff_LR-A_fit}} s, Proposed {{eff_Proposed_fit}} s, GBT-A {{eff_GBT-A_fit}} s, RF-A {{eff_RF-A_fit}} s, MLP-A {{eff_MLP-A_fit}} s |
| 2 | MODERATE | **No scaling evidence.** "Cheap" says nothing about growth | FIXED — training-size sweep on the same pair (Table S6B): Proposed rises from {{scal_Proposed_fit_lo}} s at {{scal_Proposed_n_lo}} isolates to {{scal_Proposed_fit_hi}} s at {{scal_Proposed_n_hi}}, between {{scal_ratio_min}} and {{scal_ratio_max}} times LR-A at every size. This is close to linear for *this* range |
| 3 | MODERATE | **"0 MB of additional memory"** was printed as a measurement | FIXED — reported as "below the resolution of the measurement" (peak resident set size minus a load-only process; MLP-A {{eff_MLP-A_mem}} MB is the only visible difference) |
| 4 | MODERATE | **Energy, carbon, wall-clock on realistic hardware** | NOT MEASURED, now stated. No claim about energy is made |
| 5 | MINOR | Prediction latency | Proposed {{eff_Proposed_pred}} ms per isolate against LR-A {{eff_LR-A_pred}} ms, GBT-A {{eff_GBT-A_pred}} ms, RF-A {{eff_RF-A_pred}} ms (one thread; model already loaded; feature extraction by AMRFinderPlus is *not* included and dominates real cost) |
| 6 | MINOR | Parameter and feature counts | Proposed {{eff_Proposed_params}} parameters on {{eff_Proposed_nfeat}} features (E. coli–ampicillin), against {{eff_LR-A_params}} and {{eff_LR-A_nfeat}} for LR-A; GBT-A {{eff_GBT-A_params}} (counted as 15 leaves per tree) |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Efficiency benchmark, one thread, one pair (the largest in the study: E. coli–ampicillin, 6,607 training and 1,652 test isolates) | see table above | `results/efficiency_benchmark.json`, Table S6A |
| Scaling sweep (10%, 25%, 50%, 100% of the training split) for LR-A, Proposed, GBT-A | Table S6B | same file, key `scaling` |
| Whole pipeline wall-clock (4-core CPU, no GPU) | restoring the snapshot and building the isolate tables took 9 s in a fresh clone; data plus the main experiment (76,478 result rows) took 28 min in run 2 (feature matrices are built on first use); all stages of run 2 together about 55 min (`results/experiment_logs/`; per-stage times in `code/README.md`) | logs |
| Benchmark conditions | the benchmark stage ran alone: the driver executes stages sequentially and no other job was started while it ran | run 2 stage log |

## Author response and changes
Results paragraph rewritten: repeated-fit timings, memory phrased as a resolution limit, scaling sentence added, "Energy use was not measured." Supplementary Table S6 split into S6A (cost per model) and S6B (scaling).

## Unresolved
* **Scalability beyond the data seen here is extrapolation.** The largest training set is {{scal_Proposed_n_hi}} isolates; public archives hold hundreds of thousands. Logistic regression on sparse features is expected to scale roughly linearly in non-zeros, but this was not measured beyond the range above.
* **Deployment feasibility is argued, not demonstrated.** No end-to-end pipeline (assembly → AMRFinderPlus → model) was run on new isolates, and no containerised service, versioning or monitoring was built. The hierarchy features need the same AMRFinderPlus database version used to call the elements; mismatched versions are a practical failure mode (see limitation ii).
* Timing was taken on one machine type; absolute times will differ.
