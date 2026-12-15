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
