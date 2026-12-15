# Review 10 — Reviewer #10: final adversarial review (round 10)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the deterministic run 2 and the exploratory experiments E1–E3, i.e. from the manuscript as it stands after rounds 1–9.

**Reviewer stance.** Wants this paper rejected. First looks for one reason that is fatal on its own; then lists, in order of weight, up to ten major, twenty moderate and any minor weaknesses. **Only weaknesses that are real are listed.** Items that were raised in earlier rounds and fixed are *not* repeated unless something material remains.

**Material reviewed.** Final manuscript and supplement (abstract {{abstract_words}} words, Importance statement {{importance_words}} words, {{n_citations}} citations), code package, `DEVIATIONS.md`, reviews 01–09 and their evidence files.

## A. Is there one fatal reason?

**Candidate 1 — the proposed model may only re-learn the catalogue (circularity).** The hierarchy features (H, K) come from the same AMRFinderPlus catalogue that also defines the unseen-allele design (candidates are catalogue elements whose subclass matches the drug) and the rule R1. If the model merely re-learned R1, the paper would show nothing.
*Assessment: not fatal.* (a) The hierarchy-shuffled negative control removes the gain ({{neg_mean_Proposed-shuf_NOVEL_ci}} against LR-A {{ba_LR-A_NOVEL_ci}}). (b) Proposed differs from R1 in a testable way: R1 has false resistance calls that are large for some groups, and Proposed has a lower major error rate under unseen-allele hold-out ({{me_Proposed_NOVEL}} against {{me_R1_NOVEL}}), at the price of a higher very major error rate ({{vme_Proposed_NOVEL}} against {{vme_R1_NOVEL}}). (c) The manuscript concedes that Proposed is **not reliably better than R1** where the design is closest to a new gene: whole-family hold-out {{e2c_NOVELFAM_Proposed_vs_R1_hlci}}; leave-one-species-out R1 {{rob_loso_LOSO_all_R1}} against Proposed {{rob_loso_LOSO_all_Proposed}}; and even in the confirmatory test against R1 the unseen-allele interval is wide ({{conf_NOVEL_R1_hlci}}). The claim is therefore restricted to "better than flat machine-learning encodings, complementary to the catalogue rule", which is what the data support.

**Candidate 2 — the temporal result may be noise.** Temporal gain over LR-A: {{conf_TEMPORAL_LR-A_hlci}}; one pair per species and class: {{sens_TEMPORAL_LR-A_hl}} (interval {{sens_TEMPORAL_LR-A_hl_lo}} to {{sens_TEMPORAL_LR-A_hl_hi}}, Holm p = {{sens_TEMPORAL_LR-A_holm}}); leave-one-species-out lower limits all above zero but the smallest is {{jk_TEMPORAL_lo_min}}. *Assessment: not fatal* because the paper says exactly this ("small", "not robust to the one-pair-per-class analysis", no demonstrated mechanism), and the headline claim rests on the unseen-allele regime, where every sensitivity analysis keeps the interval above zero. If a reader treated the temporal result as the main claim, it would be fragile.

**Candidate 3 — scope.** The target journal publishes microbiology with a new biological finding; this is a methods and benchmarking paper. *Assessment: this is the only reason I would call potentially fatal, and it is editorial rather than scientific.* No experiment can change it. The journal's current author instructions could not be retrieved (HTTP 403), so scope, word limits and reference style are assumptions. Mitigation: the journal-selection files name a fallback of the same publisher (mSystems), but its measured median from receipt to acceptance is 79 days (44.8% within 72 days; `journal_selection/journal_comparison.md`), which does **not** meet the author's 72-day limit, so using it would need the author's explicit agreement.

**Verdict on fatal flaws: none found in the science; one editorial risk (scope) that remains.**

## B. Major weaknesses (real ones only)

| # | Weakness | Evidence | Status |
|---|---|---|---|
| 1 | Only **eight species clusters**; the number of pairs ({{n_pairs}}) is not the effective sample size; clustered percentile intervals may be too narrow | Table 4, S15; leave-one-species-out | DISCLOSED (Limitation iv); cannot be fixed without more species |
| 2 | **No independent cohort, no wet-laboratory test**; unseen alleles are simulated by withholding | Limitations (iii), (vii) | DISCLOSED; not fixable here |
| 3 | **Unseen-allele design does not test new classes or mechanisms** ({{cov_NOVEL_cls}}% of unseen occurrences had their class seen). Whole-family hold-out halves the gain over LR-A on the same pairs ({{e2same_mean_gain_novel}} to {{e2same_mean_gain_novelfam}}) and Proposed becomes indistinguishable from R1 | Table S17A/B | DISCLOSED in Results and Limitation (iii) |
| 4 | **No demonstrated mechanism for the temporal gain.** Dose–response with the share of unseen occurrences whose family was seen: ρ = {{e3_TEMPORAL_family_rho}} (p = {{e3_TEMPORAL_family_p}}) | Table S17C | DISCLOSED; the analysis is post hoc |
| 5 | **No comparison with published end-to-end prediction tools or sequence-similarity encodings**; comparators are author-implemented (LR-A, GBT-A, RF-A, MLP-A, R1/R1b) | Methods | DISCLOSED in Limitation (v); a wider search or comparison "could narrow the gaps" |
| 6 | **Tuned-baseline experiment is small**: one model seed, four LightGBM configurations, five values of C | Table S4C/S4D, `review2.py` | DISCLOSED as exploratory; tuning effect on mean BA ≤ {{e1_maxabs_tuning_effect}} |
| 7 | **Heterogeneous phenotypes and annotation versions** ({{dbver_n}} AMRFinderPlus releases) mix sampling time with annotation changes; a renamed allele can look "unseen" | Limitation (ii) | DISCLOSED; no re-annotation with a single version |
| 8 | **Operating point is not clinically acceptable**: very major error rate {{vme_Proposed_NOVEL}} (unseen-allele) and {{vme_Proposed_TEMPORAL}} (temporal); threshold fixed at 0.5 | Table S1A, Discussion | DISCLOSED; paper states it is not a diagnostic |
| 9 | **Single database, one annotation tool, eight bacterial groups**; transfer to other catalogues (e.g. different hierarchy definitions) untested | Limitation (vii) | DISCLOSED |
| 10 | **Journal rules, impact factor, quartile and APC are unverified** (publisher site returned HTTP 403); the 72-day limit is an observed distribution, not a promise: median received-to-accepted 45 days (n = 354), 71.2% within 72 days, i.e. 28.8% above it | `journal_selection/journal_verification.md` | DISCLOSED to the user; cannot be verified from this environment |

## C. Moderate weaknesses

1. Pairs from the same species share isolates; the mixed model and the jackknife address this only partly (item B1).
2. The equivalence margin ±0.02 is conventional, not derived from a clinical or laboratory standard (Table S3A shows the intervals so another margin can be applied).
3. Isolate-weighting changes the size of the effect in both directions ({{wt_NOVEL_ci}} unseen-allele; {{wt_TEMPORAL_ci}} temporal), so "the" effect size depends on the weighting.
4. Masking probability (0.3) and the number of masked copies (4) are author choices; the sensitivity to p and to C is reported, not an optimisation on held-out species.
5. The error analysis, family-recall table (Table 6, S10), R1 false-positive families (S14), dose–response, tuned baselines, whole-family hold-out, mixed model and leave-one-species-out are **post hoc** and labelled exploratory; they are not part of the Holm family.
6. The R1 false-positive attribution is descriptive (catalogue-level), not a causal explanation; the *Klebsiella* efflux explanation was dropped because it was not supported.
7. The leakage audit is descriptive; it does not give a per-isolate probability that the test result is inflated by relatedness (same-cluster test isolates {{leak_RAND_cluster}}% under random splitting, {{leak_TEMPORAL_cluster}}% under temporal splitting).
8. Run 1 was discarded after a hash-order defect (D4) and a deterministic run 2 reported; both are in Table S16, but a sceptic may still ask whether the decision to re-run was influenced by results. The defect (feature order depended on the process hash seed) was found by the fresh-clone reproducibility audit, the decision to re-run and to make run 2 primary was logged before any new result was seen (D4), the largest change in any confirmatory estimate was {{rr_max_hl_change}}, and all six Holm decisions agree.
9. Efficiency was measured on one pair (*E. coli*–ampicillin, one thread, median of three fits), memory was below the resolution of the measurement for most models, **energy was not measured**, and scalability beyond 6,607 isolates was not tested.
10. No calibration repair is reported although ECE is about {{ece_Proposed_NOVEL}} under the unseen-allele regime.
11. The paper does not follow a formal reporting checklist for prediction-model studies; the study is a retrospective benchmark and none was required by the brief, but a checklist might be requested.
12. Related work was found by PubMed title/abstract queries (seven, plus a second pass of four), most cited articles were read at abstract level, and nine method references were not read against the text. The Introduction says "we read abstracts only", so the novelty statement is limited accordingly. Preprint servers, Google Scholar and Web of Science were not searched.
13. Word and figure limits, reference style and section order for the target journal are assumed.
14. Author names, affiliations, contributions, funding, competing interests, AI-assistance disclosure, data-repository DOI and licence are **placeholders**.

## D. Minor weaknesses
* No colour-vision-deficiency check of the figures is recorded in the package.
* The supplement is long (21 pages); a reader must move between tables S4A–S4D, S16 and S17.
* Terminology: "unseen" (Results), "withheld" (Methods) and "novel" (code and CSV column names) coexist; the manuscript uses "unseen" and "withheld", and the code keeps the protocol labels (NOVEL, TEMPORAL).
* Pair-level p-values are tabulated (Table 4 and the supplement) although the text warns against relying on them.

## E. What would change this reviewer's recommendation
An independent cohort or a second database, a comparison with at least one published prediction tool, a species-balanced design with more than eight clusters, and a test of a genuinely new class. None is possible inside this project; the manuscript's claims are scaled to what was done.

## F. Overall assessment
The experiments are internally consistent and independently recomputed (see `final_audit.md`). The conclusions are narrower than a typical methods paper: a hierarchy-aware encoding helps against flat encodings under unseen-allele shift, helps little under temporal shift, and does not displace the catalogue rule. **A recommendation of "major revision" is realistic at a journal that wants new biology; "minor revision" at a journal that accepts benchmark studies.** No guarantee of acceptance is implied.
