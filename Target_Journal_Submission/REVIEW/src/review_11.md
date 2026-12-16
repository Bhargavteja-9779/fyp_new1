# Review 11 — Reviewer #11: adversarial review of the novelty extension (E4–E6)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). It covers only what was added after the package had been declared ready: the abstention (E4), class-conditional conformal (E5) and adaptation (E6) analyses of `DEVIATIONS.md` D7, their code (`review3.py`, `review3_stats.py`), results, Table 7, Fig. 7, Supplementary Tables S18–S20 and the new manuscript text. Numbers are filled from the machine-generated result files.

**Reviewer stance.** Wants the extension removed. Looks first for a reason it should not be in the paper, then lists real weaknesses in order of weight. **Only weaknesses that are real are listed.**

**Material reviewed.** Manuscript ({{abstract_words}}-word abstract, {{n_citations}} citations), `DEVIATIONS.md` D7 (committed before the runs, commit `af994a4`) and its results note, `results/review3_stats.json`, `raw_conformal.csv`, `raw_adapt.csv`, `novelty_levels.parquet`, `tests/test_review3.py`, `evidence/independent_recompute.py`, `evidence/conformal_infinite_threshold.py`, `evidence/prior_art_rescan3.py` and `prior_art_rescan4.py`.

## A. Should the extension be in the paper at all?

**Candidate 1 — it adds analyses whose headline results are negative or null.** Of the five primary tests, one supported its pre-stated expectation (E6: gain at k = 0 minus gain at k = 10 {{e6_primary_hlci}}), one went the unfavourable way (E4, Proposed, combined rule against confidence, unseen alleles {{e4c_NOVEL_Proposed_COMB_l0p5_vs_CONF_90_hlci}}, temporal {{e4c_TEMPORAL_Proposed_COMB_l0p5_vs_CONF_90_hlci}}) and two were null (E5, Proposed: {{e5c_NOVEL_Proposed_cov_R_SIM_vs_RAND_hlci}} and {{e5c_TEMPORAL_Proposed_cov_R_LAST_vs_RAND_hlci}}). *Assessment: not a reason to remove it.* Reporting what does not work as a deployment safeguard is a contribution, the designs and expectations were fixed before the runs, and the abstract states the results as they came out. What the extension must not do is rescue the earlier flag claim; it does not, because the earlier wording ("can be flagged at prediction time") was removed from the abstract and replaced by the finding that confidence is the better abstention signal.

**Candidate 2 — it dilutes the message of a paper that already has a small temporal effect.** *Assessment: a real editorial risk, partly mitigated.* The material is confined to one labelled exploratory Results subsection, one Methods subsection, Table 7, Fig. 7 and Supplementary Tables S18–S20; the Discussion and the Conclusion mention it in one paragraph and one sentence. The manuscript grew from 24 to 29 pages (line-numbered, 1.3 line spacing) and the supplement from 21 to 28 pages. An editor who finds the core result too thin will not be persuaded by the extension; it is not offered as a rescue.

**Verdict: no reason to remove it; two editorial risks remain (dilution, and the scope question already listed in review 10).**

## B. Major weaknesses (real ones only)

| # | Weakness | Evidence | Status |
|---|---|---|---|
| 1 | **The shift-simulating calibration (SIM) is matched to the unseen-allele test design by construction** and has no counterpart in practice; its benefit for LR-A ({{e5c_NOVEL_LR_A_cov_R_SIM_vs_RAND_hlci}}) is therefore an upper bound | Results (conformal), Discussion, Limitation (xi), D7 caveat fixed in advance | DISCLOSED; the primary contrasts for Proposed (the model of interest) are null whatever the design |
| 2 | **The Wilcoxon p-values behind the E4 primary contrasts are anti-conservative** (pairs of one species share isolates; eight species clusters). The Holm-adjusted p-values are below 0.0001 while the clustered interval for temporal hold-out is {{e4c_TEMPORAL_Proposed_COMB_l0p5_vs_CONF_90_hlci}} | Table S18C | DISCLOSED in Methods ("the clustered intervals are the more cautious summary"); the effect is about half a percentage point and is described as "slightly more error", not as proof of harm |
| 3 | **One model seed and one calibration draw per pair-split.** Coverage of a conformal set varies with the random calibration split; the mean over {{e5m_NOVEL_LR_A_RAND_mondrian_cov_R_n}} pairs averages some of this but a per-pair statement is not supported | Limitation (xi) | DISCLOSED; not repeated (compute) |
| 4 | **Finite-sample rule.** A class with fewer than 9 calibration isolates is always included in the set, so its coverage is 1 by construction. This applied to 1–5% of pair-splits (largest for the resistant class under most-recent calibration); dropping them changes the Proposed contrasts by less than 0.005 in mean difference and the interval signs do not change | `evidence/conformal_infinite_threshold.py` | CHECKED here, descriptive; not added to the manuscript (post hoc) |
| 5 | **E6 labelled carriers are drawn at random from all withheld alleles**, not per allele, and the test set loses the reserved carriers; a real programme would label carriers of one new allele at a time. GBT-A changes little until k = 10 and then jumps ({{e6m_GBT_A_k3_ba}} to {{e6m_GBT_A_k10_ba}}), which I cannot explain | Results (adaptation), Fig. 7d, Limitation (xi) | DISCLOSED; unexplained |
| 6 | **Novelty levels depend on the AMRFinderPlus hierarchy and ignore genetic background**; for allele-level models level 1 error ({{e4lvl_NOVEL_LR_A_1_err}}%) exceeds level 2 ({{e4lvl_NOVEL_LR_A_2_err}}%), the opposite of the expectation recorded in D7 | Table S18A | DISCLOSED as a failed expectation; explanation untested |
| 7 | **Conformal under-coverage under shift is expected** when calibration and test data are not exchangeable. The finding is the size of the shortfall for genotype-based AST, the null effect of recency-based calibration, and the model difference, not the phenomenon | Discussion | DISCLOSED ("as expected when the test data are not exchangeable") |
| 8 | **Prior art was searched in titles and abstracts only** (PubMed; then OpenAlex and arXiv). Conformal prediction exists for patient-level clinical AMR data (reference 27, in the target journal) and for MALDI-TOF with knowledge graphs; a related preprint (KG-TRACE, *M. tuberculosis*) issues follow-up flags for uncertain predictions. None evaluates the three safeguards for genotype-based prediction under unseen-allele or temporal shift, **as far as the abstracts say** | `evidence/prior_art_rescan3.py`, `prior_art_rescan4.py`; Introduction; Discussion | DISCLOSED; absence of prior work cannot be proved |
| 9 | **Multiplicity.** {{n_numeric_claims}} numeric claims now trace to result files and the extension adds 164 paired comparisons; only five are primary. All other p-values are BH-adjusted and called exploratory | `review3_stats.json`, Tables S18C, S19B, S20B | DISCLOSED |

## C. Moderate and minor

* Table 7 shows means only; intervals are in S18–S20 (error bars were removed from Fig. 7 because species-clustered intervals for paired comparisons are wide and misleading when read side by side).
* The abstention rule withholds a fixed 10% (and 20%) of calls per pair-split; a deployed system would choose a threshold. Risk–coverage curves were not computed.
* "Confidence" is the model's own probability; the Proposed model's probabilities are not calibrated (no calibration analysis was run on them beyond the main-run ECE and Brier values).
* Only LR-A and Proposed were used in E5, and only LR-A, GBT-A and Proposed in E6; random forest and the neural network were not included.

## D. What changed in the paper because of this review

1. The abstract no longer says that unseen-element isolates "can be flagged at prediction time"; it states the confidence-versus-flag result.
2. The Methods now say that the Wilcoxon p-values of E4–E6 ignore clustering.
3. The Discussion says that conformal under-coverage is expected under non-exchangeability and that the search was limited to titles and abstracts.
4. The Results state that E5 means are over the pair-splits where the shift-simulating calibration was feasible (the clarification recorded in D7).
5. A related preprint (KG-TRACE) was added to the Introduction; the GBT-A observation was added to the adaptation paragraph.
