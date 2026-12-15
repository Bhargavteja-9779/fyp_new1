# Review 08 — Reviewer #8: the competing researcher (round 8)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2.

**Reviewer stance.** Leads a group that publishes on machine-learning prediction of resistance and would like to see this paper fail on its merits. Asks five questions: Is this incremental? Does an existing method already do it? Is another factor responsible? Are the baselines unfair? Does the data set favour the method?

**Material reviewed.** Whole manuscript and supplement, the result files, the prior-art searches.

**Verdict: MAJOR REVISION as first read; MINOR after the checks below, with two points that remain open.** The strongest objection (the design favours the method) is partly answered by data and partly conceded.

## Classified issues

| # | Class | Objection | Answer / status |
|---|---|---|---|
| 1 | MAJOR | **"Incremental: gene-family and ortholog features are old."** (Her 2018, VAMPr 2020, PARMAP 2020, KEGG-orthology features 2026) | AGREED for the features; the paper does not claim the encoding as new. What is claimed is the *measurement*: the loss under controlled unseen-allele and temporal hold-out across {{n_pairs}} pairs, and the evidence that hierarchy information, not masking or feature count, removes part of it. Prior-art searches (two PubMed passes, 11 queries) found no study that withholds alleles from training, which is stated with its search limits |
| 2 | MAJOR | **"The design favours the method."** Withheld alleles are chosen because their catalogue subclass matches the drug, and the K features encode that same catalogue subclass. Proposed is told the answer | CONCEDED IN PART. The class annotation of a withheld allele was present in training for {{cov_NOVEL_cls}}% of occurrences, so the unseen-allele result is an upper-range estimate for catalogue-matched alleles (Limitation iii and Discussion say so). Two analyses limit the damage: (a) the *temporal* split uses elements that were unseen by chance, not by selection — the gain there is smaller ({{conf_TEMPORAL_LR-A_hlci}}) and flagged isolates also do better (error {{flagerr_TEMPORAL_Proposed_fl}}% vs LR-A {{flagerr_TEMPORAL_LR-A_fl}}%); (b) the whole-family hold-out of round 5 removes the family node as well |
| 3 | MAJOR | **"Another factor explains the gain."** More features; regularisation by masking; class information alone | Tested. Shuffled H and K annotations (same sparsity, no mechanism content) remove the gain: unseen-allele {{neg_mean_Proposed-shuf_NOVEL_ci}} against LR-A {{neg_mean_LR-A_NOVEL_ci}}. A model without any allele-level feature (LR-H) is as accurate as Proposed under shift, so masking is not the cause. **Dose–response (post hoc):** across pairs, the gain over LR-A under unseen-allele hold-out rises with the share of unseen elements whose gene family or site was seen in training (Spearman ρ = {{e3_NOVEL_family_rho}}, n = {{e3_NOVEL_family_n}} pairs, unadjusted p = {{e3_NOVEL_family_p}}) and is unrelated to the share with a seen class (ρ = {{e3_NOVEL_class_rho}}). **Under temporal hold-out there is no such relation** (ρ = {{e3_TEMPORAL_family_rho}}, p = {{e3_TEMPORAL_family_p}}), so the family-level explanation is supported for the controlled design but **not demonstrated for the temporal gain**, and the Discussion now says so |
| 4 | MAJOR | **"Unfair baselines."** LR-A at C = 1, untuned GBT, R1 a rule table written by the author | PARTLY FIXED. Regularisation sweep (Proposed exceeds LR-A at every C under unseen-allele hold-out; temporal advantage shrinks from {{csens_TEMPORAL_Proposed_vs_LR-A_0.1_diff}} at C = 0.1 to {{csens_TEMPORAL_Proposed_vs_LR-A_10_diff}} at C = 10). A stronger rule baseline (R1b) was added after the main results and is labelled post hoc; Proposed still exceeds it ({{h5_NOVEL_vs_R1b_hlci}}, lower limit barely above zero). Inner-CV-tuned baselines: round 3. **Not compared:** published end-to-end predictors (e.g. ResFinder/PointFinder-based or other published ML tools) and protein-sequence-similarity models — the study asks about *encodings* of AMRFinderPlus output, not about the best available tool |
| 5 | MODERATE | **"The data set favours the method."** The genotype caller and the hierarchy come from the same catalogue (circularity); large species dominate; Pathogen Detection is biased to outbreak-linked isolates | PARTLY. Circularity: conceded, and an alternative based on sequence similarity is the obvious test that was not done. Dominance: the unit of analysis is the pair, with a species-clustered bootstrap, a leave-one-species-out analysis (all eight omissions keep a lower limit above zero for both contrasts) and an isolate-weighted analysis ({{wt_NOVEL_ci}} unseen-allele; {{wt_TEMPORAL_ci}} temporal). Sampling bias: {{leak_RAND_cluster}}% of RAND test isolates have a same-cluster neighbour in training, which is why GROUP and TEMPORAL are reported |
| 6 | MODERATE | **Pair selection.** {{npairs_NOVEL}} of {{n_pairs}} pairs enter the unseen-allele analysis and {{npairs_TEMPORAL}} the temporal one | Stated in Methods (skip rules); the other pairs have no valid draw or split. The conclusion is therefore about pairs for which the design is applicable |
| 7 | MINOR | The R1 rule "recovers every carrier by construction", so its sensitivity says nothing | Stated as such; its specificity (major error rate {{me_R1_NOVEL}}) is the relevant number |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Dose–response of the gain on coverage | see item 3 (NOVEL positive, TEMPORAL absent) | `results/review2_stats.json` (`E3_dose_response`), DEVIATIONS D5/E3 |
| Negative control | gain vanishes with shuffled annotations (also under temporal hold-out: shuffled minus LR-A {{neg_TEMPORAL_Proposed-shuf_vs_LR-A_hlci}}) | `results/raw_negctl.csv`, `review_checks.json` |
| Leave-one-species-out jackknife | 8/8 keep a positive lower limit (unseen alleles {{jk_NOVEL_hl_min}} to {{jk_NOVEL_hl_max}}; temporal {{jk_TEMPORAL_hl_min}} to {{jk_TEMPORAL_hl_max}}) | Table S15 |
| Family-level recall of withheld alleles | blaCMY {{fam_blaCMY_Proposed}}% vs {{fam_blaCMY_LR-A}}%, blaCTX-M {{fam_blaCTX-M_Proposed}}% vs {{fam_blaCTX-M_LR-A}}% (Proposed vs LR-A); small gain where relatives were well represented | Table 6, S10 |

## Author response and changes
The Discussion now (i) says that the temporal gain is not explained by relatedness in the dose–response analysis, (ii) calls the unseen-allele result an upper-range estimate, (iii) lists the missing comparison with published tools and with sequence-similarity encodings as a limitation.

## Unresolved
* No comparison with a published end-to-end resistance predictor or with a protein-language-model or alignment-based encoding.
* The circularity between catalogue-derived features and the catalogue-defined notion of "unseen" cannot be removed with this data set.
* The dose–response analysis is post hoc, at pair level and non-independent; it is descriptive only.
