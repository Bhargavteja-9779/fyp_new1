# Final audit (phases 22, 23, 34, 35, 37 and 42)

> Written by the author-agent. These are *self-conducted* audits; every check names the script or file that can be re-run (`REVIEW/evidence/`, `code/tests/`, `code/scripts/`). Numbers are filled from the machine-generated result files of the deterministic run 2 (`REVIEW/build_reviews.py`).

## Phase 22 — claim–evidence audit

**Method.** The manuscript text is a template (`manuscript/build/manuscript_text.py`). Every number in it is a key that `collect_numbers.py` reads from a result file; the build fails on an unknown key. `manuscript/claim_evidence_map.csv` lists every numeric claim with its section, sentence, key, value and source file.

| Check | Result | Script / file |
|---|---|---|
| Numeric claims with a source file | 313 of 313 | `manuscript/claim_evidence_map.csv`, `evidence/consistency_audit.py` |
| Qualitative statements ("all six remain significant", "positive for every species", "the interval reaches zero", the E1–E3 statements, …) tested against the result files | 46/46 pass; several earlier hand-typed statements were found stale or false in run 2 and replaced by generated text with a build-time assertion | `evidence/qualitative_claims_check.py` |
| Methods statements compared with the code and configuration (hyper-parameters, split rules, seeds, thresholds, E1/E2 constants) | 48/48 found in the manuscript text | `evidence/code_vs_manuscript.py` |
| Headline numbers recomputed without the project's statistics code | means for 12 model–regime cells, Wilcoxon p, Hodges–Lehmann differences and an independent clustered bootstrap agree (unseen alleles {{conf_NOVEL_LR-A_hl}}, temporal {{conf_TEMPORAL_LR-A_hl}}); balanced accuracy recomputed from the stored per-isolate predictions of 1,688 split–model combinations matches the stored value to 1.1e-16 | `evidence/independent_recompute.py` |
| Run-to-run replication (different random draw of withheld alleles) | largest change in a confirmatory Hodges–Lehmann difference {{rr_max_hl_change}}; all six Holm decisions agree | Table S16, `manuscript/build/run_comparison.py` |

**Contribution → experiment → ablation.**

| Contribution claimed | Experiment | Ablation or control |
|---|---|---|
| Accuracy loss under temporal, cluster and unseen-allele shift is measurable across many pairs | RAND, GROUP, TEMPORAL, NOVEL on {{n_pairs}} pairs; Table 3, S1 | — |
| Mechanism-hierarchy features reduce the loss against allele-level models | H1 (unseen alleles) and H2 (temporal), each against LR-A, GBT-A, R1; Holm-corrected | hierarchy only (LR-H), alleles + class, without hierarchy (noH), without class (noK), masking probability 0.1/0.5/0.7, no masking copy (K1), shuffled annotations (negative control); Tables 5, S4A, S11 |
| No cost on familiar data | H3, two one-sided tests, margin ±0.02, on RAND and GROUP | — |
| Elements unseen in training can be flagged from the genotype | H4 (Cochran–Mantel–Haenszel), triage workload and capture | flag defined from the training catalogue only |
| The benefit comes from the hierarchy | negative control, coverage of unseen elements, per-family recall, whole-family hold-out (E2), dose–response (E3, post hoc) | E3 supports this for the unseen-allele design only |
| Cheap | fit/prediction time, memory, scaling (Table S6A/B) | measured on one pair; energy not measured |

**Claims that the audit weakened, corrected or removed.** "Gain positive for every species, zero for *N. gonorrhoeae*" (it is {{spgain_NOVEL_Neisseria_gonorrhoeae}}, and the statement is now generated from the data and guarded by an assertion); an explanation of *Klebsiella* false resistance calls by efflux elements (not supported by the data, removed); statements about timing conditions in the computational review that the logs do not show (reduced to what the logs show); the novelty claim (limited to "in the literature we reviewed", abstracts only); four citations attached to sentences their abstracts do not support.

## Phase 23 — citation audit

| Check | Result | File |
|---|---|---|
| DOI-bearing references resolved against Crossref (title, first author, year, journal) | 37/37 match | `evidence/citation_audit.py`, `evidence/citation_audit.json` |
| Abstracts retrieved from PubMed and read against the sentence that cites them | 28 of 37 | `evidence/abstracts_pubmed_full.json` |
| Mis-attached citations found and fixed | 4 (e.g. a source whose abstract calls the evidence for genotype–phenotype agreement "either poor or non-existent" had been cited as showing good agreement) | review 07 |
| Not read against the text | 9 references (classical statistics and ecology methods papers; one is not indexed in PubMed and was confirmed by its Crossref record only) | review 07 |
| Citations in the manuscript | {{n_citations}}, numbered 1…n in order of first appearance, none missing, none unused | `evidence/consistency_audit.py` |
| Prior-art re-scan | eleven PubMed queries in two passes; three newly found relevant studies were added to the Introduction; nothing contradicts the narrowed claim | `evidence/prior_art_rescan*.py` |
| **Not done** | full texts, Google Scholar, Web of Science, preprint servers | — |

## Phase 34 — final consistency audit

| Check (all run on the final build) | Result |
|---|---|
| No unresolved placeholders, NaN or TODO in the manuscript (four author-completion placeholders remain by design; the cover letter has eleven bracketed fields) | pass |
| Abstract {{abstract_words}} words (assumed limit 250); Importance statement {{importance_words}} words (assumed limit 150) | pass |
| Every table and figure cited has a caption and vice versa; first citation in numerical order | pass |
| Every supplementary item cited in the main text exists in the supplement | pass |
| Reference list numbered without gaps; all in-text numbers within the list | pass |
| No inflated wording ("revolutionary", "perfect", "guaranteed", "unprecedented", "100% accurate", "solves", "state-of-the-art") | pass |
| Equations (1)–(3) present and the notation (A, H, K, masking probability, replication) matches the code | pass; checked on the rendered pages |
| Terminology: "class" (not "attribute") for the K level; "unseen-element flag"; "false resistance calls (major errors)" | fixed everywhere, including table labels |
| Statements about run 1 versus run 2, the number of tests (six), the confirmatory family and the exploratory analyses agree between Abstract, Results, Methods, Limitations, cover letter and `DEVIATIONS.md` | pass after correcting "two tests" to "six tests" in the cover letter |
| Reviews quote the same numbers as the manuscript | by construction: filled from the same files |
| README stage table, test count and run times agree with `run_all.py` and `pytest` | fixed (see phase 35) |
| Frozen protocol versus implementation | the differences found by review 04 (candidate-allele rule wording, BIOPROJECT threshold, LOSO wording, Wilcoxon-based rather than t-based H3, omitted skip rules) are logged in `DEVIATIONS.md` D4.1 and corrected in the manuscript; the frozen file was not edited |

## Phase 37 — DOCX verification (reopened and checked)

| Check | Result | How |
|---|---|---|
| Manuscript, supplement and cover letter reopen and have the expected structure (manuscript: 6 tables, 6 figures, continuous line numbers, page-number footer; supplement: 33 tables, 2 figures) | pass | `evidence/docx_check.py` (python-docx) |
| The three display equations are native, editable Word equations (Office Math) and read back correctly as LaTeX through pandoc | pass | `evidence/docx_check.py`; equations are stored in `manuscript/build/equations.json` |
| Schema validation of the three DOCX files (ECMA-376 / WordprocessingML) | **all three pass**, after fixing element-order errors that the first validation found in my table, section and settings code (table-property order, cell-border order, cell-margin order, duplicate table-layout element, line-number element position, zoom attribute) | the docx skill's `scripts/office/validate.py` |
| Visual check of the rendered pages (title page with line numbers, Table 5, the Methods page with equations, new tables S4C/S4D/S17) | pass | PDF pages rendered to images and read |
| **Not verified:** how Word itself draws the native equations | LibreOffice in this environment has no Math module and leaves the equations blank, so the PDF is converted from a variant of the same DOCX in which the equations are typeset as text (`build_manuscript.py --pdf-variant`); the two files differ only in how the three equations are drawn | stated in the README |
| **Not verified:** the target journal's file and figure requirements (resolution, file types, template) | unverified (HTTP 403) | review 07, `journal_selection/journal_verification.md` |

## Phase 35 — reproducibility audit as a stranger

The test of reproducibility was done as a stranger would do it: a **fresh `git clone` of the GitHub branch into an empty folder**, nothing carried over from the working copy except the installed pinned packages (`pip install --dry-run -r requirements.txt` reports nothing missing), a different `PYTHONHASHSEED` from the working copy, and only the commands in `code/README.md`. Six rounds were made. The first four each found a defect that is now fixed; the fifth and sixth found none. The scripts and logs are in `REVIEW/evidence/` (`reproduce_pair.py`, `compare_run_dirs.py`, `fresh_clone_audit_d6.sh/.log`, `fresh_clone_audit_final.sh/.log`, `compare_full_rerun_before_D6.json`, `compare_robust_rerun_after_D6.json`, `compare_final_full_rerun.json`).

| Round | Commit | What was run | Result | Defect found and what was done |
|---|---|---|---|---|
| 1 | `a9b7454` | unit tests; quick mode; re-computation of three species–drug pairs | tests passed (24); quick mode crashed; the pair re-computation **did not reproduce** | (a) Counts such as `tp`, `n_flag` and `prev_test` differed for *N. gonorrhoeae*–ciprofloxacin because the feature vocabulary depended on the string-hash seed (DEVIATIONS D4). Vocabulary now sorted, test added, **whole pipeline re-run; the re-run is the primary result set**, run 1 kept for comparison. (b) The statistics stage assumed that the regularisation-sensitivity runs were present (`KeyError: 'Proposed-C0.1'`); fixed. |
| 2 | `6fa11e9` | `data` stage from the snapshot; `reproduce_pair.py` | data stage ran; pair-script corrected | The pair script compared rows that belong to other stages and treated them as missing; it now compares only the rows its stage produces and fails if any re-computed row has no committed counterpart. |
| 3 | `ec65a12` | `pip` dry run, unit tests (27 passed, 1 skipped because the data had not yet been built), `data` (15 s), `reproduce_pair.py` (121 s), quick mode (hash seed 555) | three pairs **REPRODUCED** (maximum absolute difference 1.1e-16); quick mode crashed in the tables stage | The tables stage indexed an empty sensitivity section (fixed with a guard); the default stage list of `--mode full` omitted eight post hoc stages (now `ALL_STAGES`); the quick-mode outputs were tracked in git (removed from the index); the README pointed to a "Run time" section that did not exist (added). |
| 4 | `6e66615` | 28 unit tests; quick mode with the new default (137 s, exit code 0); **a complete re-run of every stage** into a new folder (4,006 s) at hash seed 777; `scripts/compare_results.py`; `evidence/compare_run_dirs.py` | `raw_results.csv`: **REPRODUCED**, 32 models, 76,478 rows, none missing on either side, maximum absolute difference 0.0. Of the 26 result files compared (CSV and JSON, `raw_results.csv` included, timing columns skipped), **23 identical within 1e-9 and 3 different** | The three that differed (`raw_robustness.csv` and its two summaries) differed only in the `element_dropout` experiment (4,901 of 19,797 rows; 10% and 30% dropout, GROUP and TEMPORAL, all four models). `perturb_rows` drew one random number per element while iterating a Python `set`, so which elements were dropped depended on the hash seed: the same class of defect as D4 in a stage D4 had not touched (DEVIATIONS D6). Sorted iteration; a test that fails on the old code and passes on the new; `robust`, `stats`, `error`, `figures`, `tables` re-run; manuscript, supplement and cover letter rebuilt. The corrected element-dropout values moved by at most 0.006 in mean balanced accuracy (largest for GBT-A) and by at most 0.004 in the Proposed-minus-LR-A difference; Proposed remains at least as accurate as LR-A in every perturbation setting and the other robustness statements are unchanged (claims Q18, Q19 re-checked). |
| 5 | `bd9e9c9` | 29 unit tests; `data`; **`robust` and `stats` stages** into a new folder at hash seed 909 (698 s); `compare_run_dirs.py --only` the three robustness files | **all three identical within 1e-9** to the committed files (`raw_robustness.csv`, `robustness_summary.csv`, `robustness_summary.json`) | none |

| 6 | `bd9e9c9` (source code, tests, configuration and scripts identical to the final commit; later commits changed only manuscript, supplement, cover letter, README, audit text, manifest and evidence files) | 29 unit tests; `data`; **a complete re-run of every stage** into a new folder (3,804 s) at hash seed 31337 (not used before); `scripts/compare_results.py`; `evidence/compare_run_dirs.py` on the whole folder | `raw_results.csv`: **REPRODUCED** (32 models, 76,478 rows, none missing on either side, maximum absolute difference 0.0); **all 26 compared result files identical within 1e-9** (0 differ, 0 missing; the two efficiency files are timing measurements and were skipped) | none |

**What this does and does not show.** The final code was re-run end to end from a fresh clone, under a hash seed that no earlier round had used, and every CSV and JSON result file it wrote agrees with the committed result file to within 1e-9 (round 6); the two defects found earlier (D4, D6) are fixed and tested. The committed run itself was made in the working copy under a different hash seed; round 6 therefore also shows that the committed numbers do not depend on that. The round-6 clone was taken at `bd9e9c9`; the commits after it do not touch `code/src`, `code/run_all.py`, `code/config` or `code/scripts` (`git diff bd9e9c9..HEAD -- code/src code/run_all.py code/config code/scripts` is empty). Not compared file by file: `predictions.parquet`, the efficiency/timing files, `run1_hash_order_comparison/`, and the figures and tables, which are derived from compared files (`compare_run_dirs.py` reads only CSV and JSON).

**Limits that remain (not verified):** other CPU architectures (LightGBM and PyTorch can differ in the last digits; every comparison here used the same machine type), Windows and macOS, other Python or package versions, and a re-download of the Pathogen Detection data (which would give a different, larger snapshot; the committed snapshot is the pinned input). Timing columns are measurements and are expected to differ. Wall-clock times: `data` 14–15 s, 29 unit tests 7–13 s, quick mode 137 s, the three-pair check 121 s, all stages 63–67 minutes (3,804 s and 4,006 s) on a 4-core CPU without a GPU.

## Phase 42 — final self-decision

**Decision: READY FOR SUBMISSION — conditional on the items below, which only the authors can complete or verify. This is a statement about the state of the package, not a prediction that the paper will be accepted or sent for review; the rejection-risk report (`rejection_risk_report.md`) lists thirteen categories of remaining risk, several of them High and some of them not fixable by computation.**

*Why this is not "NOT READY — additional experiments required".* Every contribution has an experiment and every proposed component has an ablation (Phase 22 table above); the confirmatory family was pre-specified and corrected for multiplicity; the main limitation that further computation could address (baselines that might be under-tuned, and a gain that might depend on unseen elements having seen relatives) was addressed by the exploratory experiments E1 and E2 and their results are reported even where they weaken the claim (the temporal gain is small, its lower confidence limit reaches zero in the one-pair-per-class analysis, and the whole-family gain over the catalogue rule R1 is not distinguishable from zero). The limitations that remain cannot be removed inside this project: there is no independent external cohort, the eight species groups are few clusters for the species-level inference, and the temporal gain has no demonstrated mechanism. They are disclosed in the Limitations section and the cover letter (the Abstract states that the temporal gain was small and that its one-pair-per-class interval reached zero), and the claims were narrowed to match them.

**Not done by the agent and required before submission (human):**
1. Author names, affiliations, corresponding-author details, author contributions, funding and competing-interest statements (manuscript: four bracketed fields; cover letter: eleven).
2. The AI-assistance disclosure. The experiments, code and first draft were produced by an AI coding agent; the authors must verify the work, accept responsibility for it and describe the assistance as the journal's policy requires.
3. The originality, not-under-consideration and ethics confirmations, which can only be given by the authors, and suggested and excluded reviewers.
4. A public repository with a persistent identifier and a licence for code and data.
5. **Verification against the live journal pages, which returned HTTP 403 to automated access here:** mBio's current instructions to authors (scope, article types, word and figure limits, reference style, file formats), its current impact factor and quartile, its article-processing charge and its first-decision time. All of these are marked *unverified* in `journal_selection/journal_verification.md`; the 45-day median from receipt to acceptance was computed independently from Crossref records (n = 354) and is a distribution, not a promise (71.2% of those articles were accepted within 72 days, so 28.8% took longer, and the figure says nothing about what happens to a paper that is declined or sent back for revision).

**What would change the decision to NOT READY:** the live mBio guidelines (item 5) excluding methods or benchmarking papers or requiring a structure that cannot be met without new work; a result file that no longer reproduces when the authors re-run the pipeline (the final end-to-end re-run described under Phase 35 reproduced all of them); or an error found in a claim–evidence line by the authors' own check. The fallback journal from the same publisher (mSystems) has a measured median of 79 days, which is above the 72-day limit and would need the author's agreement.

**What this package does not claim:** that the method solves resistance prediction under shift, that results will hold in another surveillance programme or in clinical practice, that the 72-day limit will be met, that any review round was independent peer review, or that the risk of rejection is low.
