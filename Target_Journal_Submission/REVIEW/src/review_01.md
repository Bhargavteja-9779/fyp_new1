# Review 01 — Reviewer #1: hostile general review (round 1)

> **Provenance.** All ten reviews in this folder are *internal, self-conducted adversarial reviews* written by the author-agent, each from a different mandated viewpoint (project brief, rounds 1–10) and each tied to checks that were actually run (evidence files are named).
> They are not independent peer reviews and must not be presented as such. Items under "Checks performed" can be re-run from the scripts in `REVIEW/evidence/` and `code/`.
> Numbers in these files are filled from the same machine-generated result files as the manuscript (`REVIEW/build_reviews.py`); they refer to the deterministic run 2 unless a review says "run 1".

**Reviewer stance.** Hostile, generalist. Wants to reject the paper and goes through novelty, significance, methodology, design, data set, baselines, statistics, reproducibility, writing, figures, references, limitations, scope fit and guideline compliance.

**Material reviewed.** The first complete manuscript and supplement (written from the frozen protocol and the first full run), the code package and the deviations log.

**Verdict on that draft: MAJOR REVISION (reject if the major items are not fixed).** After the changes below the recommendation of this reviewer would be *minor revision on content*, with scope fit still the open risk.

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | **FATAL** | none identified at the level of the central claim. The three results that could have destroyed it (the gain being a feature-count or regularisation artefact, the gain existing only for species that dominate the average, the gain disappearing when baselines are regularised differently) were each tested; see items 3, 4 and 6 | — |
| 2 | MAJOR | **Scope fit.** A method-and-benchmark paper may not interest a general microbiology readership | OPEN — mitigated, not removed (Unresolved) |
| 3 | MAJOR | **The mechanism is asserted, not shown.** Three things changed at once (hierarchy features, class features, masking). A gain could come from more features or from the regularising effect of masking | FIXED — ablation (Table 5), negative control with shuffled annotations (gain vanishes: NOVEL {{neg_mean_Proposed-shuf_NOVEL_ci}} against LR-A {{neg_mean_LR-A_NOVEL_ci}}), coverage of unseen elements, per-family recall (Table 6). The paper now says masking is *not* the main source |
| 4 | MAJOR | **Pairs of one species share isolates**, so Wilcoxon p-values over 93–101 pairs overstate the evidence | FIXED — two-stage species-clustered bootstrap is primary; mixed model; one pair per species and class; leave-one-species-out; isolate-weighted analysis. The temporal gain over LR-A does *not* survive the one-pair-per-class analysis cleanly (interval {{sens_TEMPORAL_LR-A_hl_lo}} to {{sens_TEMPORAL_LR-A_hl_hi}}) and the paper says so |
| 5 | MAJOR | **The temporal gain is small** ({{conf_TEMPORAL_LR-A_hlci}} against LR-A; {{wt_TEMPORAL_ci}} when weighted by isolates; about one point against a tuned-C baseline) | REPORTED, not fixable: abstract and Discussion call it "small"; the unseen-allele result is the headline |
| 6 | MAJOR | **Baselines were fixed, not tuned** | PARTLY FIXED — regularisation sweep for LR-A, LR-H and Proposed (Table S4B); R1b (a stronger rule) added after seeing results and labelled as such; inner-CV-tuned LR-A, GBT-A and Proposed added in round 3 |
| 7 | MAJOR | **Unverifiable numbers.** A reader cannot tell whether the numbers in the text come from the code | FIXED — every number is templated from result files (`collect_numbers.py`), `claim_evidence_map.csv` lists every templated claim with its source file and field; builds abort on unknown keys. Later rounds (4, 6) found a real reproducibility defect despite this; see review 04 |
| 8 | MODERATE | "Unseen allele" is catalogue-matched and almost always has a seen class ({{cov_NOVEL_cls}}% of occurrences) | Disclosed in Limitations (iii); a whole-family hold-out was added in round 5 |
| 9 | MODERATE | Species groups are Pathogen Detection groups, not species; two groups were silently excluded | FIXED — composition and exclusion reasons stated in Methods |
| 10 | MODERATE | Phenotypes are heterogeneous (methods, breakpoints), genotypes come from {{dbver_n}} database versions | Disclosed (Limitation ii); not fixable with public data |
| 11 | MODERATE | Probabilities are not recalibrated, so Brier/ECE are descriptive only | Stated in Methods |
| 12 | MODERATE | No external cohort, no wet-laboratory work | OPEN, disclosed (Limitation vii) |
| 13 | MINOR | Terminology varied ("attribute" and "class" for the K level); "major errors" in the abstract can be misread by non-specialists; "p = <0.0001" | FIXED in round 7 |
| 14 | MINOR | Table and figure order, caption completeness | FIXED, enforced by `consistency_audit.py` |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Re-derivation of the confirmatory statistics by an independent script that does not import the project code | means, Wilcoxon p, Hodges–Lehmann differences reproduce; BA recomputed from stored predictions matches in 1,688 comparisons (max difference 1e-16) | `evidence/independent_recompute.py` |
| Qualitative sentences (e.g. "all six", "no better than") tested against result files | 39/39 pass on run 2 | `evidence/qualitative_claims_check.py` |
| Run 1 versus run 2 | all six confirmatory comparisons significant after Holm in both runs; largest change in a Hodges–Lehmann difference {{rr_max_hl_change}} | Table S16 |

## Author response (summary)
The central claim was narrowed from "a better model" to "a measured loss under shift, and a cheap encoding that reduces it", with the temporal gain labelled small and the contribution of masking labelled minor. All fixes above are in the submitted manuscript and package.

## Unresolved
* Scope fit for the target journal is a judgement that cannot be tested; the journal's current author guidelines, scope text, quartile and APC could not be retrieved (HTTP 403 from the publisher) and are unverified.
* No independent data set, no wet-laboratory validation.
* A hostile reader can still call the contribution incremental; the defence is the evidence for the mechanism, not novelty of technique.
