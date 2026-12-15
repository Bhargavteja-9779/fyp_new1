# Review 03 — Reviewer #3: statistical validity, fairness, seeds, intervals, significance, baselines, hyper-parameters, splitting, leakage (round 3)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2.

**Reviewer stance.** A biostatistician. Does not accept p-values from non-independent units, asks what the effective sample size is, checks that every baseline had the same opportunity as the proposed model, and asks whether any choice was made after seeing test results.

**Material reviewed.** `experiments/PROTOCOL.md` (frozen), `DEVIATIONS.md`, `src/statistics/*`, `results/statistics.json`, `review_checks.json`, `review2_stats.json`, `leakage_audit.json`, Tables 4–5 and S1–S4, S15–S17.

**Verdict: MAJOR REVISION for the draft; ACCEPTABLE after the fixes, with one weakness that cannot be removed (eight species clusters).**

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | MAJOR | **Pairs are not independent.** 93–101 pairs come from 8 species and pairs of one species share isolates, so pair-level Wilcoxon p-values (down to 1e-15) are meaningless as evidence | FIXED in the way results are presented: the primary summary is the Hodges–Lehmann difference with a two-stage species-clustered bootstrap interval; Table 4 says that the p-values are anti-conservative; supporting analyses are a species random-intercept model (unseen alleles {{mixed_NOVEL_LR-A}}; temporal {{mixed_TEMPORAL_LR-A}}), one pair per species and class (temporal: Hodges–Lehmann {{sens_TEMPORAL_LR-A_hl}}, 95% interval {{sens_TEMPORAL_LR-A_hl_lo}} to {{sens_TEMPORAL_LR-A_hl_hi}}, on {{sens_TEMPORAL_LR-A_n}} pairs — the interval reaches zero), leave-one-species-out ({{jk_NOVEL_n_excl0}}/{{jk_NOVEL_n}} and {{jk_TEMPORAL_n_excl0}}/{{jk_TEMPORAL_n}} lower limits above zero) and an isolate-weighted analysis ({{wt_NOVEL_ci}}; {{wt_TEMPORAL_ci}}) |
| 2 | MAJOR | **Baseline fairness / hyper-parameters.** LR-A and GBT-A were run at fixed settings while the proposed model's masking probability and replication were also fixed *by the author* | FIXED in two steps. (a) Regularisation sweep for LR-A, LR-H and Proposed; the comparison against the *best* LR-A setting is reported (conservative: the best C is picked on the test result). (b) New exploratory experiment: LR-A, GBT-A and Proposed tuned by 3-fold cross-validation inside each training set. Tuning changed mean balanced accuracy by at most {{e1_maxabs_tuning_effect}}; Proposed with tuned C exceeded tuned LR-A by {{e1c_NOVEL_Proposed-cv_vs_LR-A-cv_hlci}} (unseen alleles) and {{e1c_TEMPORAL_Proposed-cv_vs_LR-A-cv_hlci}} (temporal) and tuned GBT-A by {{e1c_NOVEL_Proposed-cv_vs_GBT-A-cv_hlci}} and {{e1c_TEMPORAL_Proposed-cv_vs_GBT-A-cv_hlci}} |
| 3 | MAJOR | **Selection after seeing results.** R1b, the C sweep, the mixed model, the tuned baselines and the whole-family hold-out were added after the main results | DISCLOSED — each is listed in `DEVIATIONS.md` (D3.x, D5) with the date and, for D5, the pre-stated expectation written before the run; all are labelled "exploratory" in the manuscript; none enters the confirmatory family |
| 4 | MODERATE | **Seeds.** The temporal split is a single split per pair and RAND has one repeat | PARTLY FIXED — model seeds 0–2 for the stochastic learners in every regime, two repeats for GROUP, eight random draws of withheld alleles per pair for NOVEL (`PROTOCOL.md` §4 and §10). Run 2 used a *different* random draw of withheld alleles than run 1, which is an empirical seed-stability test: largest change in a confirmatory Hodges–Lehmann difference {{rr_max_hl_change}}, per-pair correlation of the gain {{rr_NOVEL_corr}} (NOVEL) and {{rr_TEMPORAL_corr}} (TEMPORAL), all six Holm-significant in both runs (Table S16). No seed was chosen after seeing results |
| 5 | MODERATE | **Multiplicity.** Many exploratory tests | Confirmatory: six tests, Holm. Exploratory: Benjamini–Hochberg within families; the text calls these descriptive. No correction across families — stated |
| 6 | MODERATE | **Equivalence margin (±0.02)** is arbitrary | Stated as a convention; the intervals ({{h3_RAND_hlci}}, {{h3_GROUP_hlci}}) are shown so a reader can apply another margin |
| 7 | MODERATE | **Unweighted mean of pair means** treats a pair with 100 test isolates like one with 5,000 | Isolate-weighted sensitivity reported; it *increases* the unseen-allele gain and *decreases* the temporal gain, and the text says so |
| 8 | MODERATE | **Leakage.** Random splits leave related isolates on both sides | Quantified over {{leak_nsplits}} splits: same-cluster test isolates {{leak_RAND_cluster}}% (RAND), {{leak_TEMPORAL_cluster}}% (TEMPORAL), {{leak_NOVEL_cluster}}% (NOVEL), {{leak_GROUP_cluster}}% (GROUP, by construction). Identical-genotype twins in training: {{leak_NOVEL_twin}}–{{leak_RAND_twin}}% of test isolates, wrong for {{leak_RAND_err}}–{{leak_TEMPORAL_err}}% of them (a gauge of genotype–phenotype discordance, **not** a ceiling) |
| 9 | MINOR | The percentile bootstrap with eight clusters may under-cover | Acknowledged in Limitation (iv); the jackknife and mixed model are the cross-checks |
| 10 | MINOR | Rounding and signs (e.g. a lower limit of −1e-16 printed as "−0.0000") | FIXED — numerical zero printed as 0.000 |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Independent recomputation of means, Wilcoxon p and Hodges–Lehmann differences without the project code | match run 2 (unseen alleles +0.0513, temporal +0.0123; the bootstrap limits agree with the project's to within about 0.001 — e.g. 0.0199–0.0896 against 0.020–0.090 — because the resampling seed differs) | `evidence/independent_recompute.py` |
| Unit tests of Holm, BH, rank-biserial, Hodges–Lehmann, TOST and cluster bootstrap against reference implementations | pass | `tests/test_statistics.py` |
| Qualitative statistical statements ("all six", "interval reaches zero", "all eight omissions", tuning effect ≤ 0.007) | 46/46 pass | `evidence/qualitative_claims_check.py` |
| Run 1 versus run 2 | see item 4 | Table S16 |
| Tuned baselines | see item 2; the selected C for Proposed spread over the whole grid (C = 0.1 in {{e1hp_NOVEL_Proposed-cv_0.1}}% and C = 10 in {{e1hp_NOVEL_Proposed-cv_10.0}}% of the unseen-allele fits; {{e1hp_TEMPORAL_Proposed-cv_0.1}}% and {{e1hp_TEMPORAL_Proposed-cv_10.0}}% of the temporal fits), so the inner search was not degenerate. The smallest GBT configuration was chosen most often ({{e1hp_NOVEL_GBT-A-cv_(7, 100, 0.1, 5)}}% and {{e1hp_TEMPORAL_GBT-A-cv_(7, 100, 0.1, 5)}}%), which suggests that larger trees overfit these data | `results/review2_stats.json` (`E1_hyperparameters`), Table S4C/S4D |

## Author response and changes
Abstract and Results carry the small-effect and non-robustness statements; Table 4's caption warns against the p-values; Table S4C/S4D, S15, S16 added.

## Unresolved
* **Eight species clusters.** No analysis can turn eight clusters into a large effective sample. The temporal comparison against LR-A is the fragile result; the unseen-allele comparison is robust to every check run.
* The tuned-baseline experiment used one model seed and a small grid; a larger search (or a different learner) was not run.
* No permutation test of the whole pipeline was run; pair-level p-values remain nominal.
* Nested model selection across species (train on some species, tune on others) was not done.
