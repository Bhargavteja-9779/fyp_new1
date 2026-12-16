# Deviations, debugging disclosures and post-freeze changes

This file is append-only. It records everything that happened after `PROTOCOL.md` was frozen (commit `da6e317`) that could
affect the interpretation of results.

## D1. Debugging runs seen before the full run (disclosure)
* While writing the experiment runner, one **quick-mode** smoke test was executed on a single pair (*Salmonella* – ciprofloxacin)
  and its summary metrics were printed to the console. A second timing run on *E. coli* – ciprofloxacin (used only to size the
  compute budget) was executed with the full configuration; its per-model fit times were inspected, accuracy metrics were not examined.
* These two pairs are part of the confirmatory set. No model, hyper-parameter, split rule or feature definition was selected
  on the basis of those numbers. The only changes made after those runs were the unit tests in `tests/` and `run_all.py`.
* Hyper-parameters (C = 1, p = 0.3, K = 5, LightGBM/RF/MLP settings) were fixed in the protocol and were **not tuned**.

## D2. Data snapshot
* NCBI Pathogen Detection "latest_snps" files move over time. The retrieval date (2026-12-15) and file provenance are in
  `data/raw/*.provenance.json`. Compressed raw snapshots are committed under `data/snapshot/` so results can be re-derived exactly.

## D3. Changes after the freeze
(none yet – append here with date, reason, and whether the change was made before or after seeing confirmatory results)

### D3.1 (2026-12-15, before any confirmatory result was inspected)
The a-priori rule table `config/drug_rules.yaml` omitted the single-agent drug `trimethoprim` (only the combination
`trimethoprim-sulfamethoxazole` was listed). The omission was noticed while enumerating eligible drugs, i.e. before the main
run finished and before any output was read. The entry `trimethoprim: [TRIMETHOPRIM]` was added. The running main job had already
loaded the old table, so the affected pair(s) (rule baseline R1 and the NOVEL split need the tokens) are re-run after the main job
and their rows replace the earlier rows (`run_all.py --stages main_fix`). No other row is touched.

### D3.2 (post-hoc, after the main run was inspected) - added rule baseline R1b
After the full main run, the pre-registered catalogue rule R1 was found to have a high major-error rate (mean ME 0.21-0.26) because
it treats intrinsic / near-ubiquitous catalogue elements (e.g. chromosomal beta-lactamases in *Acinetobacter* and *P. aeruginosa*, efflux
elements in *Klebsiella*) as resistance determinants. A reviewer could reasonably call R1 a straw man. We therefore added **R1b**, a
stronger rule baseline that uses the *same a-priori drug-to-mechanism table* as R1 but keeps an eligible allele only if it is unseen in
the training fold (class-level prior) or has training PPV >= 0.5. R1b is **post hoc**, is NOT part of the confirmatory family, and was
defined after seeing R1's results. R1 results are reported exactly as pre-registered; R1b is reported alongside as an exploratory baseline
(`run_all.py --stages extra`; splits are identical to the main run).

### D3.3 (post-hoc, exploratory) - regularisation-strength sensitivity
Because the protocol fixed C = 1 for all logistic models without tuning, a reviewer could argue the allele-only baseline is disadvantaged.
We therefore re-ran LR-A, LR-H (H+K) and Proposed with C in {0.1, 0.3, 3, 10} on the same splits (`run_all.py --stages sens`).
These runs are exploratory and are not used to change the headline configuration (C = 1 stays the pre-registered default).

### D3.4 (post-hoc, exploratory) - additional analyses added after inspecting the main results
The following analyses were added after the main and robustness results had been inspected. None of them changes the headline model,
the splits, or the confirmatory family; all are labelled exploratory in the manuscript:
* **Species random-intercept mixed model** on pair-level BA differences (sensitivity to the non-independence of pairs that share a species).
* **One-pair-per-(species, drug class)** sensitivity of the six confirmatory tests (53 pairs; drug classes fixed a priori in `config/drug_classes.yaml`).
* **Leakage audit** (`src/evaluation/leakage_audit.py`): measures how many test isolates have a same-cluster or identical-genotype isolate in
  the training set, for each regime. It only reports; no split was altered.
* **Error taxonomy, novelty-flag triage and per-pair/per-class gain** (`src/statistics/error_analysis.py`).
* **Efficiency benchmark** (`src/evaluation/efficiency.py`, single thread, E. coli - ampicillin).
* **Robustness summary** (`src/statistics/robust_stats.py`, BH-adjusted paired tests of Proposed vs LR-A under each perturbation).

### D3.5 (disclosure) - smoke tests seen while debugging the downstream stages
While developing the robustness, LOSO and statistics code, quick-mode outputs (a small subset of pairs, reduced seeds/splits) were printed to
the console, including ciprofloxacin LOSO numbers. These were used only to check that the code ran and the columns were correct. No
configuration, hyper-parameter or model definition was changed as a result.

### D3.6 (housekeeping) - predictions file pruned
`results/predictions.parquet` was reduced to the five models whose per-isolate predictions are used in the analyses (R1, R1b, LR-A, GBT-A, Proposed);
per-isolate predictions of the C-sensitivity models were not stored (their pair-level metrics are in `raw_results.csv`). The stored 56 MB version
remains in the git history of an earlier commit.

### D3.7 (post-hoc, exploratory) - review-driven checks (negative control, coverage, family recall, isolate-weighted sensitivity)
Added after the main results, the ablation and the first manuscript draft had been inspected, in response to internal adversarial review rounds
(REVIEW/review_02, _03, _04 and _05). None of them changes the headline model, the splits or the confirmatory family.
* **Negative control** (`src/evaluation/review_checks.py`, `run_all.py --stages review`): H and K annotations are randomly permuted among elements (seed 12345);
  LR-H and Proposed are re-run on the identical splits (GROUP, TEMPORAL, NOVEL; no RAND). Output `results/raw_negctl.csv`. Prediction: if the benefit comes from the
  biological content of the hierarchy, shuffled models should lose it. The prediction was stated in the review before the run; the result is reported whichever way it came out.
* **Coverage of unseen elements** (`coverage_unseen*.{csv,json}`) and **family-level recall of withheld alleles** (`family_recall*.csv`): descriptive, no model refit.
* **Isolate-weighted sensitivity** of the Proposed-minus-LR-A difference (`review_checks.json`), added because pair-level averages weight a 400-isolate pair like a 9,000-isolate pair.
* `FeatureStore.build(shuffle_hk_seed=...)` and `splits.novel_allele_splits(...)['extra']['held']` were added for these checks; default behaviour is unchanged (tests in `tests/test_review_checks.py`).
* Leakage-audit interpretation corrected before submission: the "twin label agreement" is the accuracy of a majority-phenotype lookup for isolates with an identical genotype in training;
  its complement is an *upper bound* on the unavoidable error for those isolates, not a floor (REVIEW/review_02).

### D3.8 (post-hoc, exploratory; 2026-12-15) - further review-driven checks and corrections
* **Correction of the D3.2 attribution.** D3.2 (written before any data were examined for this purpose) attributed the false resistance calls of R1 to chromosomal beta-lactamases in *Acinetobacter* and
  *P. aeruginosa* and to efflux elements in *Klebsiella*. `run_all.py --stages review` now writes `results/r1_rule_elements_by_{allele,family}.csv` (all isolates, no hold-out; descriptive). The *Acinetobacter*
  (blaOXA + blaADC) and *P. aeruginosa* (blaPDC, oprD, nalC) attributions are supported; the *Klebsiella* efflux attribution is **not** (blaCTX-M, oqxA/RND-peri, ompK35 and others each contribute 9-14%, no dominant family) and
  has been removed from the manuscript. Two further drivers were found only by looking: *Campylobacter* rplV_A103V (98% of susceptible rule-carrier calls; 77 of 3,076 carriers resistant) and *N. gonorrhoeae* mtrR
  substitutions (68%). R1 itself is unchanged (pre-registered rule table).
* **Species jackknife** of the two confirmatory contrasts against LR-A (`review_checks.json["species_jackknife"]`): added because the clustered bootstrap rests on only eight species clusters.
* **AMRFinderPlus database versions** behind the genotype lists were counted (six versions, 2025-12-03 to 2026-10-29) and reported as a limitation.
* **Pipeline fixes found by the fresh-clone reproducibility audit (REVIEW/review_06):** `run_all.py` gained a `data` stage (restore snapshot, build `data/processed`) because a fresh clone could not start otherwise;
  `run_statistics` no longer fails in quick mode when the regularisation sweep (`sens` stage) has not been run. Neither change alters any reported number.
* **Citation corrections from the citation audit (REVIEW/review_09):** ellington2017 had been cited as evidence that genotype and phenotype agree well, but the abstract says the evidence is limited; the citation was moved
  to a statement that the evidence base needs extending. feldgarden2021 was cited for "new alleles are added with every release", which its abstract does not say; wording changed. hicks2019/luftinger2021/yu2025 were
  attached to claims they do support individually. Kim 2022 and Pesesky 2016 are now cited with what their abstracts say about the failure mode (qualitative prior art).

## D4. Non-determinism found by the fresh-clone reproducibility audit; full re-run (2026-12-15)
* **Finding.** A fresh clone, built from the committed data snapshot, did not reproduce `results/raw_results.csv` for the same species-drug pair (Neisseria gonorrhoeae - ciprofloxacin: counts such as `tp`,
  `n_flag`, `prev_test` differed in 76 of 428 compared rows; temporal splits were identical). Cause: `FeatureStore.build` iterated Python `set`s of strings, so the order of the feature vocabulary (column
  order) depended on `PYTHONHASHSEED`. The unseen-allele hold-out chooses the withheld alleles by column index, so the withheld alleles differed between processes (the feature *sets* were identical).
* **Decision, taken before looking at any new result.** (i) Vocabulary construction now iterates in sorted order (`src/preprocessing/features.py`; `tests/test_determinism.py` builds the store under two hash seeds
  and compares). (ii) The whole pipeline (`run_all.py --mode full`, all stages) is re-run from scratch; **the re-run (run 2) becomes the primary result set, whatever it shows**, because run 1 cannot be reproduced
  bit-for-bit. (iii) Run 1 is kept as `results/run1_hash_order_comparison/` and compared with run 2 in the manuscript supplement as an independent replication with a different random draw of the
  withheld alleles. Nothing else (models, hyper-parameters, split rules, seeds, statistics code) is changed for run 2.
* Run 1 corresponds to git commits up to and including `a9b7454`; all earlier numbers quoted in `REVIEW/` files written before this entry refer to run 1 unless stated.

### D4.1 Statements in the frozen protocol and first manuscript draft that did not match the implementation (found by the code-versus-manuscript review, REVIEW/review_04)
* `PROTOCOL.md` (NOVEL row) says candidate alleles are "carried by 5 .. 10% of the pair's labelled isolates". The implementation (`config/default.yaml: min_carriers: 5, max_share: 0.10`; `splits.novel_allele_splits`)
  uses **at least five carrier isolates and at most 10% of the pair's isolates**. The implementation was written after the freeze commit (`da6e317`) and before any model was evaluated; the frozen text is left
  unchanged (this file is append-only) and the manuscript now states the implemented rule. All reported results use the implemented rule.
* The first manuscript draft also said that the BIOPROJECT threshold (10%) was relative to the *species'* isolates (it is relative to the pair's labelled isolates), that LOSO "removed species indicators" (there are none in the
  feature space), that H3 used Schuirmann's t-based TOST (it uses two one-sided Wilcoxon signed-rank tests on the paired differences), and it omitted the NOVEL skip rules, LightGBM sub-sampling parameters and MLP optimiser settings.
  All corrected in the manuscript; no code or result changed.

## D5. Two further exploratory experiments prompted by internal review rounds 3 and 5 (2026-12-15; written BEFORE either was run)
Both are post hoc, outside the pre-registered confirmatory family (H1-H5), and are labelled exploratory in the manuscript. Neither changes any earlier result. Code: `src/evaluation/review2.py`,
`src/statistics/review2_stats.py`, stage `review2` of `run_all.py`; outputs `results/raw_tuned.csv`, `results/raw_novelfam.csv`, `results/review2_stats.json`.

* **E1. Tuned baselines (review 3: "baselines were fixed, not tuned").** `LR-A-cv`, `GBT-A-cv` and `Proposed-cv` on the TEMPORAL and NOVEL splits of run 2. Hyper-parameters are chosen inside the *training set only* by
  3-fold stratified cross-validation on balanced accuracy (first maximum in grid order; seed 0): logistic regression and Proposed over C in {0.1, 0.3, 1, 3, 10}; LightGBM over four configurations
  (leaves/trees/learning-rate/min-leaf = 7/100/0.1/5, 15/200/0.05/5, 31/200/0.05/5, 15/400/0.03/10). Masking probability and replication of Proposed stay fixed (p = 0.3, K = 5). One model seed (0), also for TEMPORAL.
  Pre-stated expectation: tuning will raise the allele-level baselines a little and narrow, but not remove, the unseen-allele gap, because a tuned model still has no weight for an allele absent from training;
  if the gap closes, this will be reported.
* **E2. Whole-family hold-out `NOVELFAM` (review 5: "your unseen alleles always have seen relatives").** For each pair, candidate *families* are the most specific hierarchy node (gene family, or residue site for point
  mutations; the `first` node of `_token_map`) of core elements whose subclass matches the a-priori drug-mechanism table, carried by at least 5 and at most 25% of the pair's isolates (the 10% allele-level bound is
  relaxed because a family is carried by more isolates than one allele); at least 3 candidate families are required so that other drug-relevant families remain in training. 30% of candidate families (at least one) are
  withheld; **every** allele of a withheld family (any status) is withheld, all carriers go to the test set with 20% of the remaining isolates as controls, and the family node therefore has no training occurrence. Eight
  seeds per pair, same skip rules as NOVEL (>= 10 carriers, >= 50 remaining, >= 10 minority isolates in train and test). Models (untuned, as in the main analysis): R1, LR-A, GBT-A, LR-H, GBT-MR, Proposed.
  Pre-stated expectation: the gain of Proposed over LR-A will be smaller than in NOVEL because the family-level feature is no longer available (only broader ancestors and class remain); I do not know whether it will
  vanish. Whatever the outcome is will be reported, together with the number of pairs that qualify.
* **Not done.** No hyper-parameter search was run for R2, RF-A or MLP-A (they are not the confirmatory comparators); energy was not measured.
* **E3. Dose-response of the gain on coverage (added during review 8; disclosed ordering).** A quick ad hoc look at the pair-level Spearman correlation between the gain of Proposed over LR-A and the share of unseen
  elements whose family or site had been seen in training was made *before* it was written into the code; it was then added to `review2_stats.py` (`E3_dose_response`) so that the number is reproducible. It is
  descriptive (pairs of a species share isolates, so the p-value is anti-conservative) and no hypothesis was fixed in advance. It can contradict the mechanistic explanation for the temporal gain and is reported either way.

## D6. Second non-determinism, found by the full fresh-clone re-run; robustness experiments re-run (2026-12-15)
* **Finding.** A complete re-run of every stage in a fresh clone (different `PYTHONHASHSEED`; 4006 s) reproduced `raw_results.csv` exactly (76,478 rows, maximum absolute difference 0.0) and 23 of 26 compared
  result files to within 1e-9. The three that differed (`raw_robustness.csv` and its two summaries) differed **only** in the `element_dropout` experiment (4,901 of 19,797 rows; levels 10% and 30%, GROUP and TEMPORAL,
  all four models); label noise, training-set size, minority down-sampling, leave-one-BioProject-out and leave-one-species-out were identical.
* **Cause.** `perturb_rows` visited each isolate's detected elements with `for t in set(...)` and drew one random number per element, so which elements were removed depended on the string-hash order. The random
  generator seed itself was deterministic. This is the same class of defect as D4, in a stage D4's fix did not touch.
* **Decision, taken before looking at the re-run values.** (i) `perturb_rows` iterates in sorted order; `tests/test_determinism.py::test_element_dropout_independent_of_hash_seed` fails on the old code and passes on the
  new. (ii) The `robust` stage and everything downstream of `raw_robustness.csv` (`stats`, `error`, `figures`, `tables`, and then the manuscript and supplement) are re-run with `--force`; the corrected run is primary
  whatever it shows. The element-dropout experiment is exploratory, no confirmatory test depends on it, and no other model, split, seed or hyper-parameter was changed. The earlier element-dropout values are
  superseded; they remain in the git history (commits up to and including the one that introduced this entry).
* A second fresh-clone re-run of the `robust` stage under a different hash seed is used to confirm the fix (`REVIEW/final_audit.md`, Phase 35).

## D7. Novelty extension: three further experiments (E4-E6) on deployment safeguards (2026-12-16; written BEFORE any of them was run)
Prompted by a request to strengthen the novelty of the work after the package had been declared ready. The prior-art scan (`REVIEW/evidence/prior_art_rescan3.py`, PubMed only, titles and abstracts only) found
conformal prediction in antimicrobial-resistance work on patient-level clinical data (the mBio paper already cited as reference 27) and on MALDI-TOF spectra, but no study of abstention, conformal calibration
or adaptation for **genotype-based** susceptibility prediction under unseen-allele or temporal shift, and none that uses the resistance-mechanism hierarchy for them. That is a statement about this search, not proof of absence.
All three experiments are **exploratory** (post hoc with respect to PROTOCOL.md); they do not change H1-H5 or the confirmatory family; every setting below is fixed now and nothing is tuned on test data.
Everything is computed from the same data, splits, seeds and models as the main run (untuned LR-A, GBT-A, Proposed); no new hyper-parameter is searched.

* **E4. Graded novelty level and selective prediction (abstention).** For each test isolate of the TEMPORAL and NOVEL splits (seed 0 predictions of the main run; no model is refitted) a *novelty level* is computed from the
  training fold only: 0 = no allele unseen in training (the existing flag is 0); 1 = at least one unseen allele and every unseen allele belongs to a gene family / residue site that occurs in training; 2 = at least one unseen allele
  whose most specific hierarchy node does not occur in training (or that has no hierarchy node). A secondary level restricted to unseen alleles that are core elements with a subclass in the a-priori drug-mechanism table is also computed (`level_rel`).
  Uncertainty scores for abstention, all fixed in advance and untuned: CONF = 1 - |2p - 1| (the model's own probability); LEVEL = novelty level (ties broken by a seeded random number); COMB = CONF + LEVEL/2 (equal weights, no tuning);
  RAND = seeded random order (mean of 20 draws). For each pair (and, for NOVEL, each draw, then averaged within the pair) the 10% of isolates with the highest score are abstained on and balanced error rate (1 - balanced accuracy)
  is computed on the retained isolates (pairs in which a class is absent from the retained set are dropped for that comparison). **Primary contrasts (2, Holm-corrected as one family):** balanced error at 90% coverage of Proposed with COMB versus Proposed with CONF, in TEMPORAL and in NOVEL; paired
  Hodges-Lehmann difference over pairs with the species-clustered bootstrap used elsewhere. Secondary and descriptive: the same for LEVEL versus CONF, for LR-A and GBT-A, at 80% coverage, with weights 0.25, 1 and 2 instead of 0.5 on the level, the share of all errors
  and of very major errors that fall in the abstained 10%, and the error rate by novelty level (pooled; and a paired Wilcoxon test over pairs with at least 10 test isolates at both levels, level 2 versus 1 and level 1 versus 0).
  Pre-stated expectation: error rises with the level; LEVEL alone is weaker than CONF for Proposed but COMB adds a little because probabilities of allele-level models are over-confident on unseen alleles. I do not know whether COMB beats CONF for Proposed (its probabilities already use the hierarchy); if it does not, that will be reported.
* **E5. Class-conditional (Mondrian) split-conformal prediction and shift-simulating calibration.** Non-conformity score 1 - p(true class); level alpha = 0.10; a prediction set is a subset of {S, R}; thresholds per true class (class-conditional), with
  threshold +infinity (class always included) when a class has fewer than 9 calibration isolates. A marginal (single-threshold) variant is the ablation. Models: LR-A and Proposed, refitted on the proper-training set of each design.
  Calibration designs (one draw each, seeds fixed here, none selected): **RAND** - stratified random 25% of the training fold is the calibration set; **SIM (shift-simulating)** - the controlled unseen-allele procedure of PROTOCOL.md section 4 (same parameters, seed 0) is applied inside the training fold:
  the carriers of withheld drug-relevant alleles plus 20% of the remaining isolates form the calibration set, the rest the proper-training set (if no draw is feasible the pair-split falls back to RAND and is marked as such);
  **LAST (temporal only)** - the most recent 25% of the training fold (by year) is the calibration set. Evaluated on the TEMPORAL split and on every NOVEL draw of the main run. Outcomes per pair-split: coverage of resistant isolates (cov_R), of susceptible isolates (cov_S) and overall, mean set size,
  shares of singleton, two-class and empty sets, error rate among singleton sets, and cov_R among carriers (NOVEL) or among flagged isolates (TEMPORAL). **Primary contrasts (2, Holm-corrected as one family), Proposed:** cov_R(SIM) - cov_R(RAND) on NOVEL, and cov_R(LAST) - cov_R(RAND) on TEMPORAL (pair-level HL, clustered bootstrap).
  Everything else (LR-A, SIM on TEMPORAL, set sizes, marginal variant, the distance of the mean from 0.90) is descriptive. Caveat fixed now: the NOVEL test set is built with the same procedure as SIM, so SIM is matched to NOVEL by construction; SIM on TEMPORAL, where the shift arises naturally, is the unmatched check.
  Pre-stated expectation: with RAND calibration, cov_R falls below 0.90 under NOVEL (clearly for LR-A, less for Proposed); SIM raises it towards 0.90 at the price of larger sets; under TEMPORAL the effect of LAST and SIM is smaller and I do not know its sign.
* **E6. Adaptation after the first labelled carriers (NOVEL splits).** For each pair-draw with at least 15 carriers of the withheld alleles, 10 carriers are reserved by a seeded permutation (RandomState(3000 + draw)); the test set is the original test set minus these 10 (identical for every k); training
  gets the first k reserved carriers, k in {0, 1, 3, 10}. Models: LR-A, GBT-A, Proposed (untuned, as in the main run); R1 does not learn and is the fixed reference. Outcomes: balanced accuracy and recall of resistant carriers on the remaining test set. **Primary contrast (1):** the gain of Proposed over
  LR-A at k = 0 minus the gain at k = 10 (pair level, HL with clustered bootstrap; pairs with at least one eligible draw; draws averaged within pair). Descriptive: the gain at each k for LR-A and GBT-A, and the smallest k at which the mean balanced accuracy of LR-A is within 0.01 of Proposed.
  Pre-stated expectation: the gain shrinks as labelled carriers accumulate (the hierarchy helps mainly before an allele has been phenotyped); whether it reaches zero by k = 10 is unknown.
* **Multiplicity and reporting.** Primary contrasts are Holm-corrected within their family (E4: 2, E5: 2, E6: 1); every other p-value is Benjamini-Hochberg adjusted and called exploratory. All results, including those that weaken the claims, are reported; the claim-to-source map, the qualitative-claim checker and the reviews are extended accordingly.
* **Determinism.** New code iterates in sorted order and uses seeded generators only (lessons of D4 and D6); a test runs the new stages' core functions under two hash seeds.

### D7 results note (added after E4-E6 were run; the pre-specification above is unchanged and was committed in `af994a4` before any of them ran)
All three stages ran in full (`review3`, `review3_stats`; 164 paired comparisons; primary families E4: 2, E5: 2, E6: 1). Outcomes against the expectations recorded above:

* **E4.** *Expectation that error rises with novelty level: not met.* Proposed: 2.9%, 11.3%, 12.4% (NOVEL) and 3.2%, 9.7%, 12.2% (TEMPORAL) at levels 0, 1, 2; level 2 is not clearly above level 1 (HL intervals include zero), and for LR-A and GBT-A under NOVEL
  level 1 (41-42%) is above level 2 (21-22%). *LEVEL alone weaker than CONF: met.* *COMB adds a little: not met.* Both primary contrasts went the **unfavourable** way for Proposed (COMB leaves slightly more error than CONF: HL +0.0044 NOVEL, +0.0047 TEMPORAL; Holm p < 0.0001 in the unfavourable direction,
  the intervals nearly touching zero); for LR-A and GBT-A the intervals include zero. The model's own confidence is the better abstention signal and the novelty flag adds nothing to it; the manuscript's earlier statements about the flag were kept (they are descriptive) and tempered.
* **E5.** *RAND calibration below 0.90 under NOVEL (clearly for LR-A, less for Proposed): met* (resistant-class coverage 0.817 and 0.890). *SIM raises coverage towards 0.90 at the price of larger sets:* met for LR-A (0.883; set size 1.21 against 1.05; base accuracy 0.821 against 0.853), **not** for Proposed (primary, HL +0.0020, Holm p = 1.0).
  TEMPORAL: *sign unknown* - the primary LAST-versus-RAND contrast for Proposed is null (HL +0.0011, Holm p = 1.0), and no design brings either model to 0.90 (0.849-0.883). Both primary conformal contrasts are therefore null.
  *Clarification made at analysis time, not spelled out in D7 (the fallback rule above implies it):* the SIM-versus-RAND and SIM-versus-LAST contrasts, and the means shown for all designs, are restricted to pair-splits where SIM did not fall back to RAND (NOVEL: 576 of 743 pair-splits, 78 pairs; TEMPORAL: 73 of 101), because on a fallback the two designs coincide by construction.
* **E6.** *Gain shrinks as labelled carriers accumulate: met* (primary: gain at k = 0 minus gain at k = 10 = +0.0248, 95% CI +0.0051 to +0.0696, Holm p < 0.0001); the gain at k = 10 is still positive (+0.0152, +0.0095 to +0.0226) and no k in the grid brings LR-A within 0.01 of Proposed. Carriers are drawn at random from all withheld alleles, not per allele.
* A second prior-art scan after the runs (OpenAlex and arXiv, `REVIEW/evidence/prior_art_rescan4.py`) again found no study of conformal prediction, abstention or adaptation for genotype-based susceptibility prediction under unseen-allele or temporal shift; it found one related preprint (KG-TRACE, arXiv 2606.26179: a WHO mutation knowledge graph with a neural model for *M. tuberculosis*, with follow-up flags for uncertain predictions), now cited in the Introduction. Titles and abstracts only.
* The reproducibility of the new stages was checked in a fresh clone under a different hash seed (`REVIEW/evidence/fresh_clone_audit_review3.sh`; results in `REVIEW/final_audit.md`, Phase 35, round 7). No hyper-parameter, split, seed or model of the main analysis was changed.
