# Rejection-risk report (phase 41)

> Written by the author-agent after ten *internal* review rounds (`review_01.md` … `review_10.md`, `final_audit.md`). The reviews are self-conducted and are not independent peer review. Numbers are filled from the machine-generated result files of the deterministic run 2 and the exploratory experiments E1–E6.
>
> **This report does not claim that the risk of rejection is zero and does not predict acceptance.** Each entry gives RISK, EVIDENCE, SEVERITY, MITIGATION and WHETHER FIXED. "Not fixable here" means that no computation inside this project can remove the risk.

Target journal: **mBio (American Society for Microbiology)** — chosen from 80+ candidates because its measured median time from receipt to acceptance (median 45 days, n = 354 research articles) fits the author's 72-day limit and its scope covers microbial pathogenesis and antimicrobial resistance. **Not verified** (the publisher's site returned HTTP 403): impact factor, quartile, article-processing charge, first-decision time, the current author instructions. The 72-day figure is a distribution, not a guarantee: 71.2% of 354 research articles were accepted within 72 days, so 28.8% were not.

## Summary table

| # | Category | Severity | Fixed? |
|---|---|---|---|
| 1 | Novelty | High | Partly (claims narrowed) |
| 2 | Methodology | Medium–high | Partly |
| 3 | Dataset | High | No (disclosed) |
| 4 | Statistical | Medium | Partly |
| 5 | Reproducibility | Low–medium | Mostly |
| 6 | Baseline | Medium–high | Partly |
| 7 | Generalisation | High | No (disclosed) |
| 8 | Writing | Low–medium | Mostly |
| 9 | Target-journal formatting | Medium (administrative) | Unverified — authors must check |
| 10 | Citation | Low–medium | Mostly |
| 11 | Journal scope | High | No |
| 12 | Journal-specific reviewer | High | Partly |
| 13 | Publication integrity / compliance | High until completed | Placeholders — authors must complete |

## 1. Novelty
* **RISK.** A reviewer sees "hierarchy features plus input masking" as an incremental feature-engineering trick; another points to earlier work on gene-family, ontology or phylogeny-aware encodings or on structure-aware validation of resistance predictors.
* **EVIDENCE.** Review 02. Masking is not essential: the model without allele features (LR-H) reached {{ba_LR-H_NOVEL}} under unseen-allele hold-out against {{ba_Proposed_NOVEL}} for Proposed; the hierarchy carries the effect. The prior-art search was PubMed title/abstract only (seven queries plus a second pass of four) and most references were read at abstract level, so absence of prior work cannot be asserted beyond that search.
* **SEVERITY.** High.
* **MITIGATION.** The claim is the *quantification* across {{n_pairs}} species–drug pairs under controlled shifts, with a negative control, ablations and the error analysis, not a new model class. The Introduction and the cover letter say "to our knowledge" and "we read abstracts only".
* **FIXED?** Partly: claims narrowed and hedged; novelty cannot be proved.
* **ADDED AFTER THE READINESS DECISION (E4–E6, `DEVIATIONS.md` D7).** To strengthen novelty beyond the encoding itself, three safeguard analyses were pre-specified and then run: abstention (E4), class-conditional conformal prediction (E5) and adaptation with a few labelled carriers (E6). A fresh scan (PubMed, then OpenAlex and arXiv; titles and abstracts only; `evidence/prior_art_rescan3.py`, `prior_art_rescan4.py`) found conformal prediction for patient-level clinical data (reference 27, in mBio) and for MALDI-TOF spectra, but no study of the three safeguards for genotype-based prediction under unseen-allele or temporal shift. **The outcome is mixed and is reported as such:** E6 confirmed its expectation (the advantage of the hierarchy encoding shrinks with labelled carriers but is still {{e6c_LR_A_k10_hl}} at k = 10); E4 did not (confidence is the better abstention signal and the novelty level adds nothing; the combined rule left slightly more error for Proposed, {{e4c_NOVEL_Proposed_COMB_l0p5_vs_CONF_90_hl}} and {{e4c_TEMPORAL_Proposed_COMB_l0p5_vs_CONF_90_hl}}); both E5 primary contrasts were null and no calibration design restored nominal coverage under temporal hold-out. Residual risk: a reviewer may read E4–E6 as an unfocused add-on or as diluting the message; the negative findings are the honest contribution (they say what does *not* work as a safeguard) and the earlier flag claims were tempered accordingly.

## 2. Methodology
* **RISK.** (a) Unseen alleles are simulated by withholding catalogue alleles chosen with the same catalogue that supplies the hierarchy (circularity). (b) The design never withholds a new class. (c) Hyper-parameters of the proposed model were set by the author.
* **EVIDENCE.** The gain vanishes when hierarchy annotations are shuffled (negative control, review 10, Candidate 1). {{cov_NOVEL_cls}}% of unseen occurrences had their class seen. E2 (whole-family hold-out): gain over LR-A {{e2c_NOVELFAM_Proposed_vs_LR-A_hlci}}, over R1 {{e2c_NOVELFAM_Proposed_vs_R1_hlci}}. E1: inner-cross-validation tuning moved mean balanced accuracy by at most {{e1_maxabs_tuning_effect}}.
* **SEVERITY.** Medium–high.
* **MITIGATION.** E1, E2, E3, the shuffle control and a C sweep; for E4–E6 the designs, expectations and primary tests were committed before the runs (D7), results are reported whatever their direction, and two caveats are stated: the shift-simulating calibration is matched to the unseen-allele test design by construction, and the labelled carriers of E6 are drawn at random from all withheld alleles; wording ("withheld", "unseen in training"); Limitation (iii).
* **FIXED?** Partly. A design with truly new mechanisms or an independent cohort is out of reach here.

## 3. Dataset
* **RISK.** One database, one annotation tool, {{n_species}} bacterial groups; heterogeneous phenotyping methods and breakpoints; {{dbver_n}} AMRFinderPlus database versions mixed with time; surveillance sampling bias; groups are not strictly species.
* **EVIDENCE.** Methods and Limitations (ii), (vii), (x); review 05. Spearman correlation of database version with collection year {{dbver_rho_year}}. Isolate-weighted analysis changes the effect sizes ({{wt_NOVEL_ci}}; {{wt_TEMPORAL_ci}}).
* **SEVERITY.** High.
* **MITIGATION.** Everything is disclosed and the claims are scoped to the data; an exploratory submitter-project hold-out ({{rob_bioproject_BIOPROJECT_all_n}} pairs) and leave-one-species-out hold-out ({{rob_loso_LOSO_all_n}} pairs) are reported.
* **FIXED?** No. There is no independent cohort, no re-annotation with a single database version and no wet-laboratory confirmation.

## 4. Statistical
* **RISK.** Pairs of one species are not independent and there are only eight species clusters; the temporal gain is small and fragile; many analyses were added after the main results; the equivalence margin is conventional.
* **EVIDENCE.** Review 03. Temporal gain over LR-A {{conf_TEMPORAL_LR-A_hlci}}; one pair per species and class {{sens_TEMPORAL_LR-A_hl}} (interval {{sens_TEMPORAL_LR-A_hl_lo}} to {{sens_TEMPORAL_LR-A_hl_hi}}). Unseen-allele gain {{conf_NOVEL_LR-A_hlci}}; leave-one-species-out lower limits above zero in {{jk_NOVEL_n_excl0}}/{{jk_NOVEL_n}} (unseen alleles) and {{jk_TEMPORAL_n_excl0}}/{{jk_TEMPORAL_n}} (temporal). Independent recomputation of means, Wilcoxon p-values and Hodges–Lehmann differences matched.
* **SEVERITY.** Medium.
* **MITIGATION.** Clustered bootstrap intervals, mixed model, one-pair-per-class, jackknife, isolate weighting, Holm correction of six pre-specified tests, labelling of exploratory work, run-to-run replication (largest change in a confirmatory estimate {{rr_max_hl_change}}).
* **FIXED?** Partly. Eight clusters cannot be turned into more.

## 5. Reproducibility
* **RISK.** A reader cannot re-run the pipeline; results depend on library versions or the hash seed; no persistent identifier for code and data.
* **EVIDENCE.** Two dependences on the Python string-hash seed were found by fresh-clone audits and fixed: the feature-vocabulary order (DEVIATIONS D4; the whole pipeline was re-run and the re-run became the primary result set) and the order in which the element-dropout experiment visits elements (D6; the robustness stage and everything downstream were re-run). Final audit (`final_audit.md`, phase 35, seven rounds; the E4–E6 stages were re-run on their own in a fresh clone and reproduced, but were not part of a complete re-run of all stages): fresh clones from GitHub under different hash seeds; 35 unit tests pass; three species–drug pairs re-computed agree with the committed results (maximum absolute difference 1.1e-16); and a complete re-run of every stage of the final code in a fresh clone reproduced `raw_results.csv` exactly (76,478 rows, difference 0.0) and all 26 compared CSV and JSON result files within 1e-9. Other CPU architectures, operating systems and package versions were not tested. Quick mode crashed twice (statistics stage, tables stage) and the default stage list of full mode omitted eight post hoc stages; the audits found these and they are fixed.
* **SEVERITY.** Low–medium.
* **MITIGATION.** Pinned requirements, data snapshot with provenance, one entry point, README with run times and a verification procedure, `scripts/compare_results.py`.
* **FIXED?** Mostly. Still open: a repository DOI and a licence (authors), and last-digit differences for LightGBM and PyTorch on other CPU architectures.

## 6. Baselines
* **RISK.** Comparators are author-implemented (logistic regression, gradient boosting, random forest, MLP, catalogue rule R1/R1b); no published end-to-end predictor or sequence-similarity encoding is included; R1 is a rule written from the AMRFinderPlus subclass field, not a published clinical rule set.
* **EVIDENCE.** Limitation (v); review 03 and 10. Tuned baselines (E1) were not better in any way that changes the conclusions (tuning effect ≤ {{e1_maxabs_tuning_effect}}).
* **SEVERITY.** Medium–high.
* **MITIGATION.** Same splits and features for all models; a regularisation sweep reports the best-C baseline; R1b added as a stronger rule; tuned baselines.
* **FIXED?** Partly. No comparison with published tools was run.

## 7. Generalisation
* **RISK.** Results may not carry over to other species, other catalogues, other databases, prospective use, or genuinely new mechanisms.
* **EVIDENCE.** Review 05. Whole-family hold-out halves the gain over LR-A on the same pairs ({{e2same_mean_gain_novel}} to {{e2same_mean_gain_novelfam}}); leave-one-species-out: R1 {{rob_loso_LOSO_all_R1}}, Proposed {{rob_loso_LOSO_all_Proposed}}, LR-A {{rob_loso_LOSO_all_LR-A}}. The temporal gain has no demonstrated mechanism (dose–response ρ = {{e3_TEMPORAL_family_rho}}, p = {{e3_TEMPORAL_family_p}}). Conformal sets did not reach the nominal coverage of resistant isolates under temporal hold-out for either model ({{e5_temporal_covR_min}} to {{e5_temporal_covR_max}}); a calibration set that simulates the shift helped an allele-level model but is not available in practice.
* **SEVERITY.** High.
* **MITIGATION.** Claims scoped; the manuscript states that the catalogue rule remains useful when sensitivity to new alleles or transfer to a new species is the priority.
* **FIXED?** No.

## 8. Writing
* **RISK.** Dense text; long supplement (28 pages); mixed vocabulary ("unseen", "withheld", "novel" in code); abstract of {{abstract_words}} words close to the assumed limit; reviewers may find the exploratory analyses distracting.
* **EVIDENCE.** Review 07 and the consistency audit: no unresolved placeholders, tables and figures cited in order, reference numbering consistent, no inflated wording.
* **SEVERITY.** Low–medium.
* **MITIGATION.** Terminology unified; exploratory analyses confined to labelled subsections and the supplement; plain-language Importance statement ({{importance_words}} words).
* **FIXED?** Mostly. A native-speaker or domain-editor pass is advisable.

## 9. Target-journal formatting
* **RISK.** The author instructions could not be retrieved; word limits, section order, reference style, figure specifications and data-availability requirements are **assumed** (abstract ≤ 250 words, Importance ≤ 150 words, numbered references in order of citation, Results–Discussion–Materials and Methods order). A wrong assumption causes an administrative return, not a scientific rejection.
* **EVIDENCE.** `journal_selection/journal_verification.md`; consistency audit against the assumed limits.
* **SEVERITY.** Medium (administrative).
* **MITIGATION.** The authors must compare the DOCX and the cover letter with the live instructions before submission.
* **FIXED?** Unverified.

## 10. Citation
* **RISK.** A reference does not support the sentence that cites it; a reference is missing or wrong; relevant work is absent.
* **EVIDENCE.** {{n_citations}} citations. Every DOI of the 37 DOI-bearing references resolves to the cited title, first author, year and journal (Crossref); abstracts of 28 were read against the citing sentence; four mis-attachments were found and fixed; nine references (classical statistics and ecology methods papers) were not read against the text; no full texts were read.
* **SEVERITY.** Low–medium.
* **MITIGATION.** Citations were restricted to what abstracts support; the Introduction states that only abstracts were read.
* **FIXED?** Mostly.

## 11. Journal scope
* **RISK.** mBio publishes microbiology with new biological findings; this is a methods and benchmarking paper, so an editor may decline without review.
* **EVIDENCE.** Review 10, Candidate 3. A 2026 mBio paper on AMR prediction (reference 27) shows that the topic is within range, but one precedent is not a policy.
* **SEVERITY.** High — the largest single risk.
* **MITIGATION.** The cover letter says plainly that this is a methods study with microbiological content and leaves the scope decision to the editors. A fallback of the same publisher (mSystems) has a measured median of 79 days, which **exceeds** the 72-day limit; using it needs the author's agreement.
* **FIXED?** No.

## 12. Journal-specific reviewer
* **RISK.** mBio reviewers will ask for biological insight, wet-laboratory or independent-cohort confirmation and clinical relevance; computational reviewers will ask for external validation and published comparators.
* **EVIDENCE.** Reviews 01, 05, 08 and 09.
* **SEVERITY.** High.
* **MITIGATION.** Family-level recall (Table 6, S10), R1 false-positive families (S14), a negative control, an explicit "not a diagnostic" paragraph, error rates reported alongside balanced accuracy (very major error rate {{vme_Proposed_NOVEL}} under unseen-allele and {{vme_Proposed_TEMPORAL}} under temporal hold-out).
* **FIXED?** Partly. The requests for an independent cohort and for wet-laboratory data cannot be met here.

## 13. Publication integrity and compliance
* **RISK.** Missing or incorrect declarations; undisclosed AI assistance; unverifiable authorship; claim of originality or of simultaneous non-submission made on the authors' behalf; reading the self-conducted reviews as independent peer review; misreading the 72-day figure as a promise.
* **EVIDENCE.** Placeholders remain by design for author names and affiliations, contributions, funding, competing interests, AI-assistance disclosure, repository DOI and licence, ethics statement, reviewer suggestions and the originality / not-under-consideration confirmation (4 in the manuscript, 11 in the cover letter). No result, citation or statistic is invented: {{n_numeric_claims}} numeric claims in the manuscript each have a source file (`claim_evidence_map.csv`); 57 qualitative statements and 59 code-versus-manuscript statements were tested; headline numbers were recomputed independently. The discarded first run is disclosed. Data are public and de-identified.
* **SEVERITY.** High until completed; none of it is scientific.
* **MITIGATION.** Authors must complete and confirm every placeholder; the journal's AI policy must be read; the self-conducted reviews must not be submitted or described as peer review.
* **FIXED?** Not by the agent. Submission without these items would be non-compliant.

## What this report does not say
It does not estimate a probability of acceptance, does not claim that any category is risk-free, and does not promise a decision within any number of days.
