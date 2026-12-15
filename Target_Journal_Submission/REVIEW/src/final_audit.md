# Final audit (phases 22, 23, 34 and 35)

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
| No unresolved placeholders, NaN or TODO in the manuscript (three author-completion placeholders remain by design) | pass |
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

{{phase35_placeholder}}
