# Review 04 — Reviewer #4: ML methodology and code-versus-manuscript consistency (round 4)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2.

**Reviewer stance.** An ML methodologist who does not trust the Methods section and reads the code to see whether the paper describes what the code does: feature construction, split construction, leakage paths, thresholds, class weights, seeds, stochastic learners, and statistics code.

**Material reviewed.** `src/` (features, splits, models, metrics, statistics), `config/*.yaml`, `experiments/PROTOCOL.md`, `DEVIATIONS.md`, the unit tests (25 when this review was written, 28 now: three were added for the whole-family hold-out), and the Methods section of the manuscript.

**Verdict: MAJOR REVISION for the draft reviewed; PASS after the fixes.** One reproducibility defect that would have invalidated a claim ("all results can be re-derived") and five statements in the Methods that did not match the code.

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | **MAJOR (reproducibility; would have been FATAL for the claim "bit-for-bit reproducible")** | `FeatureStore.build` iterated Python `set`s of strings. The order of the feature columns therefore depended on `PYTHONHASHSEED`, and the unseen-allele hold-out picks withheld alleles *by column index*, so two processes withheld different alleles. A fresh clone did not reproduce the stored results for *N. gonorrhoeae*–ciprofloxacin (76 of 428 compared rows differed; temporal rows were identical) | **FIXED and re-run.** Iteration is sorted; `tests/test_determinism.py` builds the store under two hash seeds and compares; the whole pipeline was re-run (run 2 is primary, decision logged before looking, `DEVIATIONS.md` D4). Run 1 is kept and compared with run 2 (Table S16): largest change in any mean balanced accuracy {{rr_max_abs_mean_ba_change_novel}}, in any confirmatory Hodges–Lehmann difference {{rr_max_hl_change}}, per-pair correlation of the Proposed−LR-A difference {{rr_NOVEL_corr}} (unseen alleles) and {{rr_TEMPORAL_corr}} (temporal) |
| 2 | MAJOR | Methods said NOVEL candidates are carried "by 5–10% of isolates"; the code (and `config/default.yaml`) uses *at least five carrier isolates and at most 10% of the pair's isolates*. The frozen `PROTOCOL.md` has the same loose wording | FIXED in the manuscript (rule stated as implemented); frozen text left unchanged and the discrepancy logged (`DEVIATIONS.md` D4.1). No result changes |
| 3 | MODERATE | BIOPROJECT threshold described as relative to the species; it is relative to the pair's labelled isolates | FIXED (text) |
| 4 | MODERATE | LOSO described as "species indicators removed"; the feature space never contained any | FIXED (text) |
| 5 | MODERATE | H3 described as a t-based TOST; the code runs two one-sided Wilcoxon signed-rank tests on the paired differences | FIXED (text) |
| 6 | MODERATE | Methods omitted NOVEL skip rules, LightGBM sub-sampling, MLP optimiser settings, the one-pair-per-class selection rule and the temporal-split exclusion of isolates without a year | FIXED (text); `evidence/code_vs_manuscript.py` now checks 37 constants against the manuscript text (37/37 found) |
| 7 | MODERATE | The Proposed model was described in words only; a reader could not tell how masking and weights interact with regularisation | FIXED — formal definition (Eq. 1–3) added; the 1/K sample weight makes the replicated set weigh as much as the original so that C means the same as for LR-A |
| 8 | MINOR | `quick` mode crashed in the statistics stage when the regularisation sweep had not been run; `run_all.py` had no `data` stage, so a fresh clone could not start | FIXED (both guarded; no number changes) |

## Checks performed (evidence)
| Check | Result |
|---|---|
| **Leakage by vocabulary.** Feature vocabularies are fitted on the training fold only | Confirmed in `run_experiments.run_pair`: columns with no training occurrence are dropped (`seen = Xf[tr].sum(0) > 0`); unseen elements contribute nothing at test time. The unseen-allele split asserts that no withheld allele occurs in the training set (assertion in `splits.novel_allele_splits`, unit-tested) |
| **Leakage by cluster.** | GROUP: {{leak_GROUP_cluster}}% of test isolates share a cluster with training (must be 0; audited over {{leak_nsplits}} splits). RAND, TEMPORAL, NOVEL: {{leak_RAND_cluster}}%, {{leak_TEMPORAL_cluster}}%, {{leak_NOVEL_cluster}}% — reported, not hidden |
| **Threshold and class weights** | Threshold 0.5 for every probabilistic model; balanced class weights for all learners, so probabilities are not calibrated (stated; Brier/ECE are descriptive only) |
| **Test-set peeking** | No model selection uses test data in the main analysis. The regularisation sweep and R1b were added after seeing the main results (labelled exploratory, `DEVIATIONS.md`). The tuned baselines of round 3 select hyper-parameters by cross-validation *inside* the training set |
| **Seeds** | Stochastic learners (GBT, MLP, RF, masked LR) use fixed seeds; TEMPORAL uses three model seeds (one split only), RAND/GROUP/NOVEL one seed per split with many splits. No seed was selected after seeing results |
| **Independent re-implementation of the statistics** | `evidence/independent_recompute.py` recomputes means, Wilcoxon p-values and Hodges–Lehmann differences from `raw_results.csv` without importing the project code and recomputes balanced accuracy from stored predictions (1,688 comparisons, max difference 1e-16) |
| **Unit tests** | 29 tests pass (hierarchy parsing, masking, splits, metrics, statistics, determinism of the vocabulary and of the element-dropout perturbation, whole-family hold-out) |

## Author response and changes
Items 1–8 above are in the code, the manuscript and the supplement. The reproducibility defect is described in the Methods ("Software and reproducibility") instead of being silently repaired: a reader should know that an earlier run existed and why it was discarded.

## Unresolved
* The negative-control feature stores (`processed_shufHK`) are built from the same sorted-iteration code; their equivalence with a run-1-style build was not tested separately (the negative-control results were regenerated in run 2).
* Some learners (MLP, LightGBM) are deterministic only for a fixed thread count and library version; the package pins versions in `requirements.txt` but exact floating-point equality across platforms is not claimed.
* The probability outputs of the balanced learners are not calibrated; calibration-based claims are not made.
