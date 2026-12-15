# Review 05 — Reviewer #5: data-set validity, generalisation, domain shift, robustness, external validity, deployment (round 5)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2 and of the exploratory experiments E1–E3.

**Reviewer stance.** A clinical-microbiology laboratory scientist and AMR surveillance epidemiologist. Asks whether the labels can be trusted, whether the isolates represent anything outside the database, and whether a reader could take the paper as evidence that sequence-based prediction is ready for a laboratory.

**Material reviewed.** Data section and Methods, Tables 1, 3, 5, S1, S9, S11–S12, S17, `data/snapshot/*.provenance.json`, `results/coverage_unseen.json`, `results/raw_robust.csv`, `results/raw_novelfam.csv`, the Limitations section.

**Verdict on the first draft: MAJOR REVISION. After the changes below: minor revision on content, with the lack of an independent cohort remaining the principal limitation.**

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | MAJOR | **Single source.** Everything is one public database (NCBI Pathogen Detection, 30,796 isolates, 336,373 labelled calls, 108 species–drug pairs, 8 species groups) annotated with one tool. There is no independent cohort | NOT FIXABLE inside this project. The Abstract and Limitation (vii) say it, and the shift regimes are the only generalisation evidence offered: submitter-project hold-out (BIOPROJECT, 102 pairs: Proposed 0.893, LR-A 0.877, R1 0.822) and leave-one-species-out (LOSO, 76 pairs: R1 0.809, Proposed 0.791, LR-A 0.732). Both are labelled exploratory |
| 2 | MAJOR | **Labels are heterogeneous.** Phenotypes come from different laboratories, methods and breakpoint editions; intermediate calls are collapsed; no re-testing | DISCLOSED — Methods describe the label rules; Limitations (ii) and (viii) state that heterogeneous methods and breakpoints, and genotype–phenotype discordance, bound what any genotype-only model can reach. The leakage audit shows that isolates with an identical genotype in training disagree in phenotype in 2.7–5.4% of cases, which is a gauge of genotype–phenotype discordance **plus** label noise, not a measured noise rate |
| 3 | MAJOR | **"Unseen allele" is simulated, not discovered.** Withholding catalogue alleles tests recovery of known elements whose hierarchy neighbours are in training. A genuinely new gene has no catalogue entry | PARTLY FIXED — wording changed throughout ("withheld", "unseen in training"); coverage analysis shows that for the controlled hold-out 69% of unseen occurrences had their family seen and 99% their class, so the design does **not** test new classes or mechanisms. New experiment E2 withholds *whole families*: mean 3.4 of 10.6 candidate families per draw (78 pairs, 584 draws). Gain over LR-A (Hodges–Lehmann) is +0.020 (95% CI +0.008 to +0.076); on the same 77 pairs the mean gain is +0.039 here against +0.063 when single alleles are withheld; Proposed is not distinguishable from the catalogue rule R1 (+0.035 (95% CI -0.028 to +0.152)). Recall of withheld resistant carriers: Proposed 76%, LR-A 55%, GBT-A 52%, R1 99% (R1 is high by construction: it reads the catalogue subclass directly) |
| 4 | MAJOR | **Deployment claim.** A reader could take the unseen-element flag and the accuracy figures as a diagnostic claim | FIXED — a "not a diagnostic" paragraph in the Discussion; no clinical-utility claim; the flag is presented as a triage aid whose workload (10.6% of isolates flagged, 29.1% of errors captured in the temporal regime, lift 2.7) is reported, with error rates among flagged isolates (11.0% against 3.2% among unflagged) |
| 5 | MODERATE | **Database drift.** Annotation uses AMRFinderPlus database versions that change over time; later isolates are annotated with later releases | DISCLOSED AND QUANTIFIED (Limitation (ii)) — 6 versions between 2025-12-03 and 2026-10-29; Spearman correlation between version and collection year 0.30. The temporal split therefore mixes sampling time with annotation-version differences; the manuscript states this. A re-annotation of all isolates with one version was not done |
| 6 | MODERATE | **Sampling bias.** Pathogen Detection over-represents outbreak and surveillance isolates; some species (+0.140 unseen-allele gain for *Salmonella* against +0.002 for *N. gonorrhoeae*) dominate the effect | DISCLOSED — per-species gains reported (Table S9); the isolate-weighted analysis changes the summaries (+0.094 (95% CI +0.024 to +0.131); +0.009 (95% CI +0.002 to +0.021)); no claim about prevalence or about clinical populations |
| 7 | MODERATE | **Species groups are not species** (e.g. *Klebsiella* includes other *Klebsiella* species and *K. aerogenes*; two further groups did not reach the inclusion rule) | FIXED in Methods and in `provenance.json`; Limitation (x) |
| 8 | MODERATE | **The mechanism is supported for the controlled design only.** Post hoc pair-level correlation between the gain and the share of unseen occurrences whose family was seen: unseen-allele design ρ = +0.28 (p = 0.008, n = 93); temporal split ρ = −0.11 (p = 0.291, n = 101) | REPORTED AS IS — the manuscript says the temporal gain has no demonstrated mechanism and that the analysis is post hoc (the exploratory look preceded the coded version; DEVIATIONS.md D5/E3) |
| 9 | MODERATE | **Genetic context** (plasmid versus chromosome, copy number, expression) is absent from the features | DISCLOSED — Limitation (ix) |
| 10 | MODERATE | **Temporal shift is one split per pair**, with a fixed cut-off rule | DISCLOSED — a single temporal split cannot show how performance changes over time; sliding-window evaluation not done |
| 11 | MINOR | The paper never reports calibration for a deployed threshold | Expected calibration error reported for every regime (Table S1H); no recalibration experiments |
| 12 | MINOR | Pair-level results hide pairs with very few resistant isolates | Inclusion rule (at least 400 labelled isolates and 50 in the minority class per pair; at least 10 minority isolates in each temporal test set) stated in Methods and fixed before any model was run |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Coverage of unseen elements by training hierarchy | unseen-allele: family 69%, any ancestor 98%, class 99%; temporal: 54%, 91%, 96% | `results/coverage_unseen.json`, Table S12 |
| Whole-family hold-out (E2) | see item 3; per-species gains positive for all seven species with pairs, largest *Salmonella* (+0.126), smallest *N. gonorrhoeae* (+0.004) | `results/raw_novelfam.csv`, `results/review2_stats.json`, Table S17 |
| Dose–response (E3) | see item 8 | `results/review2_stats.json` |
| Submitter-project and species hold-outs | see item 1; under LOSO the catalogue rule is nominally best and Proposed is not distinguishable from it (Benjamini–Hochberg p = 1.000) | `results/raw_robust.csv`, Fig. S2, Results text |
| Leakage audit | see review 03, item 8 | `results/leakage_audit.json`, Table S7 |

## Author response and changes
Added the controlled whole-family experiment E2 and the dose–response analysis E3 and reported both with their negative parts; reworded "novel" to "unseen"; added the unseen-element flag workload; added the "not a diagnostic" paragraph; added database-version drift to Limitations.

## Unresolved
* **No independent cohort, no wet-laboratory confirmation, no prospective evaluation.** These cannot be added by computation on the same database.
* A genuinely new class or mechanism (no seen family, no seen class) is outside every design here; E2 reduces but does not remove the catalogue-neighbour dependence.
* The temporal gain is small, its mechanism unexplained, and it is on a mixture of annotation versions.
* The conclusions are about the eight species groups and the drug classes represented; extrapolation to other organisms, other databases or other annotation tools is untested.
