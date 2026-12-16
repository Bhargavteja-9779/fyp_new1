"""Manuscript text.  {{key}} -> number from the machine-generated result files (see collect_numbers.py);
[[ref1,ref2]] -> numbered citation.  Nothing numeric is typed by hand except protocol constants that are fixed in
config/default.yaml and experiments/PROTOCOL.md (K=5, p=0.3, C=1, margins, seeds)."""

TITLE = ("Mechanism-hierarchy features improve the robustness of genome-based antibiotic susceptibility "
         "prediction to unseen resistance alleles and temporal drift")

RUNNING_TITLE = "Robust genotype-to-phenotype AST prediction"

KEYWORDS = ("antimicrobial resistance; antibiotic susceptibility testing; whole-genome sequencing; AMRFinderPlus; "
            "machine learning; distribution shift; surveillance")

ABSTRACT = (
    "Genome-based susceptibility prediction is usually validated by random cross-validation, yet deployed "
    "models meet later isolates, unseen lineages and novel alleles. We assembled a "
    "leakage-audited benchmark of {{n_isolates}} isolates and {{n_pairs}} species–drug pairs from eight bacterial groups "
    "and compared random, SNP-cluster-disjoint, temporal and controlled "
    "unseen-allele hold-outs. Allele-level logistic regression lost accuracy under shift: balanced accuracy was {{ba_LR-A_RAND}} "
    "for random splits, {{ba_LR-A_TEMPORAL}} for temporal and {{ba_LR-A_NOVEL}} for unseen-allele hold-out, mainly "
    "through missed resistance (very major error rate {{vme_LR-A_NOVEL}}). Annotating each detected element with its AMRFinderPlus hierarchy position "
    "(allele, gene family, drug class) and masking allele-level features during training "
    "raised balanced accuracy to {{ba_Proposed_TEMPORAL}} (temporal) and {{ba_Proposed_NOVEL}} (unseen alleles). Both "
    "pre-specified tests remained significant after Holm correction (Hodges–Lehmann difference {{conf_TEMPORAL_LR-A_hl}} "
    "temporal, {{conf_NOVEL_LR-A_hl}} unseen alleles), also against tuned baselines, but the temporal gain was small and not robust to "
    "one-pair-per-class analysis. The gain shrank but persisted ({{e2c_NOVELFAM_Proposed_vs_LR-A_hl}}) when whole gene families were withheld. "
    "Accuracy under random and cluster-disjoint splits was equivalent (±0.02). A hierarchy-only model matched the full model, and "
    "shuffled annotations removed the gain. "
    "A catalogue rule recovered every carrier by construction but made many more false resistance calls. "
    "In exploratory safeguard analyses, withholding the 10% least confident calls cut Proposed's balanced error from {{e4m_NOVEL_Proposed_NONE_100_ber}} to "
    "{{e4m_NOVEL_Proposed_CONF_90_ber}} (unseen alleles), a flag for unseen elements added nothing to confidence, conformal sets covered {{e5m_TEMPORAL_Proposed_RAND_mondrian_cov_R}} of resistant isolates "
    "under temporal hold-out (nominal 0.90), and ten labelled carriers narrowed the gain over LR-A "
    "({{e6gain_k0}} to {{e6gain_k10}}) without closing it. Predictors should be validated under shift."
)

IMPORTANCE = (
    "Sequencing is increasingly used to predict whether a bacterial isolate will resist an antibiotic, but new resistance gene "
    "variants keep appearing, and isolates collected next year will differ from those used for training. We show "
    "that conventional predictors, which treat every resistance allele as an unrelated feature, miss resistance "
    "more often when the allele is new, and that random cross-validation overstates what can be expected in "
    "surveillance. Telling the model that an allele belongs to a known gene family and drug class reduces missed resistance "
    "under these conditions without loss of accuracy on familiar data. Withholding the calls the model is least sure about removes "
    "more error than flagging unrecognised elements, prediction sets promising 90% coverage of resistant isolates fall short under shift, "
    "and a few newly labelled isolates narrow the remaining gap without closing it. The data are retrospective public surveillance records, not a clinical validation."
)

# ---------------------------------------------------------------------------------------------------------------
BODY = [
("h1", "INTRODUCTION"),
("p", "Whole-genome sequencing is now routine in public-health surveillance, and catalogues of resistance determinants such as "
      "the NCBI AMRFinderPlus database allow a genome to be translated into a list of resistance elements [[feldgarden2019,feldgarden2021]]. "
      "For several pathogens this list agrees well with phenotypic susceptibility testing [[mcdermott2016,feldgarden2019]], although expert review has stressed that the evidence "
      "for genome-based susceptibility prediction still needs to be extended and standardised [[ellington2017]], "
      "and national surveillance programmes such as NARMS pair isolate genomes with susceptibility data [[karp2017]]. Machine-learning "
      "models trained on such pairs promise to go beyond the catalogue by learning which elements matter for which drug and by "
      "capturing interactions between them [[nguyen2018,nguyen2019,moradigaravand2018,her2018,aytanaktug2020,ren2021,dillon2024]]; "
      "recent reviews summarise the field and its open problems [[kim2022]]."),
("p", "Reported accuracies of such models are high, but they are usually estimated by random cross-validation. Bacterial "
      "genomes are not independent samples. Closely related isolates occur on both sides of a random split, sampling is "
      "biased towards particular lineages and sources, and resistance can be confounded with phylogeny, which degrades models trained on structured samples [[yu2025]]. "
      "Random k-fold cross-validation can overestimate the performance of resistance predictors [[luftinger2021]], and performance varies between data sets, drugs and populations [[hicks2019]]. "
      "Cross-validation designs that respect structure are well established in ecology [[roberts2017]] and have begun to be used "
      "for resistance prediction [[luftinger2021]], and a recent benchmark found that rule-based and machine-learning predictors rank "
      "differently depending on how closely related the training and test genomes are [[hu2024]]. A related but distinct "
      "problem has received less attention. A deployed model is applied to isolates collected <i>after</i> it was trained and "
      "will meet resistance alleles that were not in its training data, because resistance catalogues keep expanding [[feldgarden2021]]. The failure mode has been noted qualitatively: in a "
      "comparison on 78 Enterobacteriaceae isolates, novel variants of known resistance factors confounded a rule-based algorithm, and low-frequency resistance genes that were unseen or rarely seen in training caused errors in a machine-learning algorithm [[pesesky2016]]; "
      "a review notes that machine-learning models typically treat genes as independent predictors, with no consideration of structural and functional linkages, and may be inaccurate when new variants of known resistance genes emerge [[kim2022]]. "
      "In the literature we reviewed we did not find a study that measures, across "
      "many species and drugs, how much accuracy is lost when the test set contains alleles never seen in training, or when it "
      "post-dates the training data, nor one that asks whether the way detected elements are encoded changes that loss. A model trained for "
      "Salmonella MIC prediction was reported to be stable over time [[nguyen2019]], but that analysis addressed one species and "
      "one model family."),
("p", "Richer encodings have been tried. A KEGG-orthology representation outperformed gene presence–absence in <i>Acinetobacter baumannii</i> with validation in an independent cohort [[zheng2026]], and a preprint describes multiscale features (gene clusters, protein domains) analysed by time and location [[ghosh2025]]. A preprint couples the WHO mutation knowledge graph with a neural genomic model for <i>Mycobacterium tuberculosis</i> and issues laboratory follow-up flags for uncertain predictions [[garg2026kgtrace]]. Reviews call for prospective temporal and external validation of resistance predictors [[sardar2026]]. As far as their abstracts state, none of these studies withheld alleles from training or compared hierarchy-based encodings of a curated catalogue across species; we read abstracts only, so this statement is limited to what they report there."),
("p", "Biologically, an unseen allele is rarely unrelated to the training data. A new <i>bla</i><sub>CTX-M</sub> variant belongs to a known "
      "family of extended-spectrum β-lactamases [[bush2010]], and a new substitution at a known <i>gyrA</i> codon acts on the same "
      "target as the substitutions already seen [[hooper2015]]. A model that treats every allele as an independent indicator "
      "cannot use this relationship: an allele with no training occurrences simply has no learned weight. The AMRFinderPlus "
      "reference gene hierarchy and its class and subclass annotations encode exactly the missing information. Pan-genome and "
      "ortholog-based features have been used before [[kim2020vampr,li2020parmap,her2018]], but, to our knowledge, not as a deliberate "
      "defence against unseen alleles, and not evaluated under controlled unseen-allele and temporal hold-outs."),
("p", "We therefore asked three questions. First, how much do standard allele-level predictors lose under temporal, "
      "cluster-disjoint and unseen-allele evaluation compared with random splits? Second, does adding hierarchy and "
      "class features, together with allele-masking augmentation that forces the model to rely on them, reduce that loss without harming "
      "performance on familiar data? Third, which component is responsible, and can the isolates for which the model is least "
      "reliable be identified at prediction time? A fourth, exploratory question followed: whether a deployed predictor can be made safer under these shifts by "
      "abstaining on uncertain calls, by conformal prediction sets or by adding a few newly labelled isolates. Conformal prediction has been applied to patient-level resistance prediction from clinical data [[indadiaz2026]]; "
      "in the literature we searched we did not find it, or abstention, evaluated for genotype-based prediction under unseen-allele and temporal shift. We answer these questions on a public data set of {{n_isolates}} isolates and {{n_pairs}} "
      "species–drug pairs, with the hypotheses, splits and statistics fixed in a protocol that was committed before any model was "
      "evaluated."),

("h1", "RESULTS"),
("h2", "A leakage-audited benchmark of {{n_pairs}} species–drug pairs"),
("p", "The benchmark comprises {{n_isolates}} isolates from eight bacterial groups, with {{n_calls}} resistant or susceptible "
      "phenotype calls (resistant fraction {{res_frac_overall}}; collection years {{year_min}}–{{year_max}}) distributed over {{n_pairs}} species–drug pairs that met "
      "the pre-set inclusion rule (Table 1). Genotypes are the AMRFinderPlus element lists deposited with the isolates; phenotypes are "
      "the laboratory-reported calls, and no phenotype information entered any feature. Each element was mapped into the "
      "AMRFinderPlus catalogue ({{pct_tokens_resolved}}% of token occurrences resolved) and represented at three levels "
      "(Fig. 1): the exact allele (A; {{n_allele_features}} features), its ancestors in the gene hierarchy, or the residue "
      "site and gene for point mutations (H; {{n_hier_features}} features), and its catalogue class and subclass (K; {{n_class_features}} features)."),
("table", "table1"),
("fig", "fig1_method_schematic.png", "Fig. 1",
 "Study design. (A) Each detected element is represented at three resolutions: the exact allele (A), its ancestors in the "
 "AMRFinderPlus hierarchy (H) and its class and subclass (K). During training the allele-level entries are randomly zeroed in "
 "replicated copies of the training set (allele masking), which forces the classifier to use H and K features. (B) Four "
 "hold-out regimes: random, SNP-cluster-disjoint, temporal, and controlled unseen-allele hold-out."),
("p", "We compared four evaluation regimes (Methods). RAND is five-fold stratified cross-validation ({{nsplits_RAND}} splits). "
      "GROUP keeps every Pathogen Detection SNP cluster entirely within one fold ({{nsplits_GROUP}} splits). TEMPORAL trains on isolates "
      "collected up to a pair-specific cutoff year and tests on later ones ({{npairs_TEMPORAL}} pairs). NOVEL is a controlled "
      "unseen-allele hold-out: for each pair, a subset of alleles that confer the drug's expected mechanism are withheld from "
      "training, and every isolate that carries one of them is placed in the test set ({{npairs_NOVEL}} pairs, {{nsplits_NOVEL}} draws). "
      "A leakage audit over {{leak_nsplits}} splits (Supplementary Table S7) confirmed that no cluster was shared between training and test under GROUP, "
      "whereas {{leak_RAND_cluster}}% (RAND), {{leak_TEMPORAL_cluster}}% (TEMPORAL) and {{leak_NOVEL_cluster}}% (NOVEL) of test isolates had a "
      "same-cluster isolate in the training set. Between {{leak_NOVEL_twin}}% and {{leak_RAND_twin}}% of test isolates had an "
      "isolate with an identical allele-level genotype in the training set. Assigning such an isolate the majority phenotype of its training "
      "twins was wrong for {{leak_RAND_err}}–{{leak_TEMPORAL_err}}% of them, which gauges the genotype–phenotype discordance in these data: a "
      "genotype-only model cannot avoid errors of about this size for isolates whose genotype is already well represented in training."),

("h2", "Allele-level models lose accuracy under temporal and unseen-allele shift"),
("p", "The models compared are listed in Table 2 and defined in Methods. Logistic regression on allele-level features (LR-A) reached a mean balanced accuracy of {{ba_LR-A_RAND_ci}} under random "
      "splits, but {{ba_LR-A_GROUP_ci}} with cluster-disjoint splits, {{ba_LR-A_TEMPORAL_ci}} with temporal hold-out and "
      "{{ba_LR-A_NOVEL_ci}} with unseen-allele hold-out (Table 3, Fig. 2; values are means over species–drug pairs with "
      "species-clustered bootstrap intervals). Gradient-boosted trees (GBT-A), random forests (RF-A) and a one-hidden-layer network (MLP-A) "
      "were no better than LR-A in any regime, so the loss is not specific to the learner (secondary metrics are in Supplementary Table S1). Under unseen-allele "
      "hold-out the loss was mostly missed resistance: the very major error rate of LR-A rose from {{vme_LR-A_RAND}} (random) to "
      "{{vme_LR-A_NOVEL}}, whereas its major error rate stayed at {{me_LR-A_NOVEL}}."),
("table", "table2"),
("fig", "fig2_balanced_accuracy_by_regime.png", "Fig. 2",
 "Balanced accuracy by evaluation regime. Points are means over species–drug pairs; bars are 95% species-clustered bootstrap "
 "intervals. R1 is the pre-specified AMRFinderPlus catalogue rule; LR-H uses hierarchy and class features without any allele-level feature."),
("table", "table3"),

("h2", "Hierarchy and class features improve accuracy under shift (pre-specified tests)"),
("p", "Adding hierarchy (H) and class (K) features to the allele-level indicators, and training with allele masking (the "
      "“Proposed” model), raised balanced accuracy under temporal hold-out to {{ba_Proposed_TEMPORAL_ci}} and under "
      "unseen-allele hold-out to {{ba_Proposed_NOVEL_ci}} (Table 3). Both pre-specified hypotheses were supported against all three "
      "comparators after Holm correction (Table 4, Fig. 3). Under unseen-allele hold-out the Hodges–Lehmann median paired "
      "difference against LR-A was {{conf_NOVEL_LR-A_hlci}} (Proposed better in {{conf_NOVEL_LR-A_wins}} of {{conf_NOVEL_LR-A_n}} pairs). "
      "Under temporal hold-out it was {{conf_TEMPORAL_LR-A_hlci}} ({{conf_TEMPORAL_LR-A_wins}} of {{conf_TEMPORAL_LR-A_n}} pairs), a "
      "significant but small gain. Against gradient-boosted trees the differences were {{conf_NOVEL_GBT-A_hlci}} (unseen alleles) and "
      "{{conf_TEMPORAL_GBT-A_hlci}} (temporal), and against the catalogue rule R1 they were {{conf_NOVEL_R1_hlci}} and "
      "{{conf_TEMPORAL_R1_hlci}}. Discrimination and calibration under unseen-allele hold-out followed the same pattern (AUROC {{auroc_Proposed_NOVEL}} for Proposed and "
      "{{auroc_LR-A_NOVEL}} for LR-A; Brier score {{brier_Proposed_NOVEL}} and {{brier_LR-A_NOVEL}}; expected calibration error {{ece_Proposed_NOVEL}} and {{ece_LR-A_NOVEL}})."),
("table", "table4"),
("fig", "fig3_paired_differences.png", "Fig. 3",
 "Paired differences in balanced accuracy (Proposed minus comparator) for each species–drug pair, grouped by species, under the "
 "unseen-allele (left) and temporal (right) hold-outs."),
("p", "Species–drug pairs within a species share isolates, so pair-level Wilcoxon p-values are anti-conservative and we do not "
      "rely on them. Three analyses address this. First, the confidence intervals in Table 4 come from a two-stage bootstrap that "
      "resamples species and then pairs within species. Second, a mixed-effects model with a species random intercept gave "
      "{{mixed_NOVEL_LR-A}} (unseen alleles) and {{mixed_TEMPORAL_LR-A}} (temporal) against LR-A, with all six intervals excluding zero. "
      "Third, a sensitivity analysis that keeps one pair per species and drug class (Supplementary Table S2) gave Hodges–Lehmann differences against LR-A of "
      "{{sens_NOVEL_LR-A_hl}} (unseen alleles; interval {{sens_NOVEL_LR-A_hl_lo}} to {{sens_NOVEL_LR-A_hl_hi}}; {{sens_NOVEL_LR-A_n}} pairs) and "
      "{{sens_TEMPORAL_LR-A_hl}} (temporal; interval {{sens_TEMPORAL_LR-A_hl_lo}} to {{sens_TEMPORAL_LR-A_hl_hi}}; "
      "{{sens_TEMPORAL_LR-A_n}} pairs). The interval for the temporal comparison against LR-A therefore reaches zero when only independent "
      "pairs are retained (Holm-adjusted p = {{sens_TEMPORAL_LR-A_holm}}), and the comparison against R1 under unseen-allele hold-out "
      "does as well (interval {{sens_NOVEL_R1_hl_lo}} to {{sens_NOVEL_R1_hl_hi}}). Because the intervals rest on only eight species clusters, we also left each species out in turn: the Hodges–Lehmann difference against LR-A stayed positive with a lower limit above zero in {{jk_NOVEL_n_excl0}} of {{jk_NOVEL_n}} omissions for unseen alleles "
      "(range {{jk_NOVEL_hl_min}} to {{jk_NOVEL_hl_max}}) and {{jk_TEMPORAL_n_excl0}} of {{jk_TEMPORAL_n}} for temporal hold-out (range {{jk_TEMPORAL_hl_min}} to {{jk_TEMPORAL_hl_max}}; Supplementary Table S15). Weighting pairs by the size of their test sets gave a larger unseen-allele gain ({{wt_NOVEL_ci}}) and a smaller temporal gain ({{wt_TEMPORAL_ci}}), "
      "because the temporal improvement is concentrated in smaller pairs. We regard the unseen-allele gain over LR-A and GBT-A as "
      "robust, and the temporal gain over LR-A as real but small (below one percentage point when weighted by isolates)."),
("p", "Per-pair McNemar tests on the pooled predictions agreed in direction. After Benjamini–Hochberg adjustment, Proposed was "
      "significantly better than LR-A in {{mcn_NOVEL_LR-A_better}} of {{mcn_NOVEL_LR-A_n}} pairs under unseen-allele hold-out and worse in "
      "{{mcn_NOVEL_LR-A_worse}}, and better in {{mcn_TEMPORAL_LR-A_better}} and worse in {{mcn_TEMPORAL_LR-A_worse}} of "
      "{{mcn_TEMPORAL_LR-A_n}} pairs under temporal hold-out. The mean gain was positive for {{nspecies_pos_NOVEL}} of {{nspecies_NOVEL}} species under unseen-allele hold-out "
      "(smallest for <i>N. gonorrhoeae</i>, {{spgain_NOVEL_Neisseria_gonorrhoeae}}, one pair) and for {{nspecies_pos_TEMPORAL}} of {{nspecies_TEMPORAL}} species under temporal hold-out; the exception, "
      "<i>N. gonorrhoeae</i> ({{spgain_TEMPORAL_Neisseria_gonorrhoeae}}), rests on {{pairs_Neisseria_gonorrhoeae}} pairs."),

("h2", "No cost on familiar data"),
("p", "Under random and cluster-disjoint splits the Proposed model had balanced accuracy of {{ba_Proposed_RAND_ci}} and "
      "{{ba_Proposed_GROUP_ci}}. Proposed was equivalent to LR-A within ±0.02 balanced accuracy in both regimes (two one-sided tests, "
      "p {{h3_RAND_p}} and {{h3_GROUP_p}}; Hodges–Lehmann differences {{h3_RAND_hlci}} and {{h3_GROUP_hlci}}; Supplementary Table S3A), and nominally slightly better. "
      "The in-distribution accuracy of every model is therefore a poor guide to its behaviour under shift: the ranking of the "
      "allele-level learners, and their gap to the hierarchy-aware models, widens from random to unseen-allele hold-out."),

("h2", "The gain depends on the mechanism hierarchy, not on masking"),
("p", "We removed each component in turn (Table 5, Fig. 4; paired statistics in Supplementary Table S4A). Models that used no allele-level information at all (LR-H) "
      "were as accurate under shift as the full model ({{ba_LR-H_NOVEL}} versus {{ba_Proposed_NOVEL}} under unseen-allele hold-out "
      "and {{ba_LR-H_TEMPORAL}} versus {{ba_Proposed_TEMPORAL}} under temporal hold-out) and slightly less accurate under random "
      "and cluster-disjoint splits ({{ba_LR-H_RAND}} versus {{ba_Proposed_RAND}} and {{ba_LR-H_GROUP}} versus {{ba_Proposed_GROUP}}). "
      "Removing the hierarchy level from the Proposed model reduced balanced accuracy most under unseen-allele hold-out (difference "
      "{{abl_NOVEL_Proposed-noH_hlci}}; Benjamini–Hochberg p = {{abl_NOVEL_Proposed-noH_pbh}}), more than removing the class level "
      "({{abl_NOVEL_Proposed-noK_hlci}}; p = {{abl_NOVEL_Proposed-noK_pbh}}). Allele masking added a very small gain under unseen-allele "
      "hold-out and no clear gain under temporal hold-out: the same features without masking scored lower than Proposed by {{abl_NOVEL_LR-MR_hlci}} (unseen alleles; p = "
      "{{abl_NOVEL_LR-MR_pbh}}) and {{abl_TEMPORAL_LR-MR_hlci}} (temporal; p = {{abl_TEMPORAL_LR-MR_pbh}}). Masking probabilities between 0.1 and "
      "0.7 gave indistinguishable results (Table 5), and the same representation also improved gradient-boosted trees "
      "(GBT-MR; {{ba_GBT-MR_NOVEL}} versus {{ba_GBT-A_NOVEL}} for GBT-A under unseen-allele hold-out), so the effect is not specific to logistic regression."),
("table", "table5"),
("fig", "fig4_ablation.png", "Fig. 4",
 "Ablation. Median paired difference in balanced accuracy of each variant relative to the Proposed model (Hodges–Lehmann "
 "estimates with species-clustered 95% bootstrap intervals). Negative values mean the variant is worse than Proposed."),
("p", "Because the headline model used a fixed regularisation strength (C = 1) without tuning, we asked whether a better-tuned allele-level baseline "
      "would close the gap (exploratory, defined after the main results were seen). Re-running LR-A, LR-H and Proposed with C between 0.1 and 10 "
      "left the ordering unchanged (Supplementary Table S4B). Under unseen-allele hold-out Proposed exceeded LR-A at every C (differences {{csens_NOVEL_Proposed_vs_LR-A_0.1_diff}} "
      "at C = 0.1 to {{csens_NOVEL_Proposed_vs_LR-A_10_diff}} at C = 10). Under temporal hold-out the advantage shrank with weaker regularisation, from "
      "{{csens_TEMPORAL_Proposed_vs_LR-A_0.1_diff}} at C = 0.1 to {{csens_TEMPORAL_Proposed_vs_LR-A_10_diff}} at C = 10. Compared with the "
      "best-performing LR-A setting (C = 3 for temporal, C = 0.3 for unseen-allele hold-out), the Hodges–Lehmann differences of Proposed with "
      "C = 1 were {{csens_TEMPORAL_Proposed_C1_vs_bestC_LR-A_3_hlci}} and {{csens_NOVEL_Proposed_C1_vs_bestC_LR-A_0.3_hlci}}. The temporal advantage over a tuned "
      "allele-level model is thus about one percentage point. We also let the data choose: hyper-parameters selected by three-fold cross-validation inside each training set "
      "(C for logistic regression and Proposed; four LightGBM configurations; exploratory; Supplementary Tables S4C and S4D) changed mean balanced accuracy by at most {{e1_maxabs_tuning_effect}} for any model, and "
      "Proposed with tuned C exceeded tuned LR-A by {{e1c_NOVEL_Proposed-cv_vs_LR-A-cv_hlci}} (unseen alleles) and {{e1c_TEMPORAL_Proposed-cv_vs_LR-A-cv_hlci}} (temporal), and tuned GBT-A by "
      "{{e1c_NOVEL_Proposed-cv_vs_GBT-A-cv_hlci}} and {{e1c_TEMPORAL_Proposed-cv_vs_GBT-A-cv_hlci}}. The untuned Proposed model also exceeded both tuned baselines under both hold-outs."),

("h2", "The gain depends on the content of the hierarchy annotations"),
("p", "The improvement could in principle reflect the extra features or the regularising effect of masking, not the biological information in the hierarchy. "
      "We therefore permuted the H and K annotations among elements (negative control; exploratory). Shuffling preserves the number and sparsity of the features "
      "but removes the link between an element and its mechanism, and it removed the benefit. Under unseen-allele hold-out, Proposed with shuffled annotations "
      "reached {{neg_mean_Proposed-shuf_NOVEL_ci}}, no better than LR-A (difference {{neg_NOVEL_Proposed-shuf_vs_LR-A_hlci}}) and well below the unshuffled model "
      "(Proposed minus shuffled {{neg_NOVEL_Proposed_vs_Proposed-shuf_hlci}}; better in {{neg_NOVEL_Proposed_vs_Proposed-shuf_wtl}} pairs). Under temporal hold-out the "
      "shuffled model reached {{neg_mean_Proposed-shuf_TEMPORAL_ci}} (Proposed minus shuffled {{neg_TEMPORAL_Proposed_vs_Proposed-shuf_hlci}}; shuffled minus LR-A "
      "{{neg_TEMPORAL_Proposed-shuf_vs_LR-A_hlci}}). Shuffled annotations slightly hurt under cluster-disjoint splits (shuffled minus LR-A {{neg_GROUP_Proposed-shuf_vs_LR-A_hlci}}). "
      "Without allele-level features, shuffling reduced accuracy from {{neg_mean_LR-H_NOVEL}} (LR-H) to {{neg_mean_LR-H-shuf_NOVEL}} under unseen-allele hold-out (Table 5)."),
("p", "The hierarchy can only help if an unseen element is related to elements seen in training. Among the {{cov_NOVEL_occ}} unseen-element occurrences in test isolates "
      "under unseen-allele hold-out, {{cov_NOVEL_fam}}% belonged to a gene family or residue site that was present in training, and {{cov_NOVEL_anyh}}% had at least one "
      "hierarchy ancestor in training. Under temporal hold-out ({{cov_TEMPORAL_occ}} occurrences) the shares were {{cov_TEMPORAL_fam}}% and {{cov_TEMPORAL_anyh}}%. Class "
      "or subclass annotations were present in training for {{cov_TEMPORAL_cls}}% (temporal) and {{cov_NOVEL_cls}}% (unseen-allele) of occurrences, but classes are broad, "
      "and the finer family or site level is the more informative figure. Unseen elements are thus usually related to known mechanisms, but under temporal shift only about half ({{cov_TEMPORAL_fam}}%) share a gene family or site with an "
      "element seen in training; the rest are linked to training data only through broader ancestors or classes."),
("p", "The recovery of withheld alleles was concrete at the level of gene families (Table 6; all {{fam_n_families}} families in Supplementary Table S10). Among resistant carriers of withheld "
      "alleles, Proposed recovered {{fam_blaCMY_Proposed}}% of carriers of <i>bla</i><sub>CMY</sub> alleles against {{fam_blaCMY_LR-A}}% for LR-A, {{fam_blaCTX-M_Proposed}}% against "
      "{{fam_blaCTX-M_LR-A}}% for <i>bla</i><sub>CTX-M</sub>, {{fam_gyrA_Proposed}}% against {{fam_gyrA_LR-A}}% for <i>gyrA</i> substitutions and {{fam_dfrA_Proposed}}% against "
      "{{fam_dfrA_LR-A}}% for <i>dfrA</i>. The difference was small where related alleles were well represented in training (for example <i>bla</i><sub>NDM</sub>, <i>parE</i>, <i>parC</i> and "
      "<i>ompK36</i>). R1 recovers every carrier by construction. Counts are carrier draws, so the same isolate can contribute to several draws and pairs."),
("table", "table6"),
("h2", "Withholding whole gene families reduces the gain but does not remove it"),
("p", "The unseen-allele design withholds alleles but leaves their gene family in the training data. In a harder design (exploratory; Methods; Supplementary Table S17A) every allele of a withheld gene family or "
      "residue site was removed from training, so that the family node of the hierarchy had no training occurrence and only broader ancestors and the drug class remained. The design applied to {{e2_n_pairs}} pairs "
      "({{e2_n_draws}} draws; {{e2_mean_held}} of {{e2_mean_cand}} candidate families withheld on average). Mean balanced accuracy was {{e2_Proposed_ba_ci}} for Proposed, {{e2_LR-A_ba}} for LR-A, {{e2_GBT-A_ba}} for GBT-A and "
      "{{e2_R1_ba}} for R1. Proposed exceeded LR-A by {{e2c_NOVELFAM_Proposed_vs_LR-A_hlci}} (Proposed better, tied, worse in {{e2c_NOVELFAM_Proposed_vs_LR-A_wtl}} pairs) and GBT-A by {{e2c_NOVELFAM_Proposed_vs_GBT-A_hlci}}, "
      "but its difference from the catalogue rule R1 was not distinguishable from zero ({{e2c_NOVELFAM_Proposed_vs_R1_hlci}}). On the {{e2same_n}} pairs that also have allele-level draws, the gain over LR-A was {{e2same_mean_gain_novelfam}} "
      "here against {{e2same_mean_gain_novel}} when only alleles were withheld (difference in gain {{e2c_NOVELFAM-vs-NOVEL_gain_NOVELFAM_vs_gain_NOVEL_hlci}}). Resistant carriers of withheld families were called resistant in "
      "{{e2_recall_Proposed}}% of cases by Proposed, {{e2_recall_LR-A}}% by LR-A, {{e2_recall_GBT-A}}% by GBT-A and {{e2_recall_R1}}% by R1. Relatedness at the level of the family node therefore accounts for part of the benefit; the rest "
      "persists when only broader ancestors and the class remain. The gain was concentrated in <i>Salmonella</i> ({{e2sp_Salmonella}}) and small in <i>E. coli</i>/<i>Shigella</i> ({{e2sp_Escherichia_coli_Shigella}}), "
      "<i>Klebsiella</i> ({{e2sp_Klebsiella}}) and <i>P. aeruginosa</i> ({{e2sp_Pseudomonas_aeruginosa}}). The design did not test a new drug class or an unrelated mechanism."),
("h2", "Isolates that carry unseen elements are less reliably classified and can be flagged"),
("p", "Any test isolate carrying an allele-level element absent from the training set was flagged as carrying an unseen element. Under temporal "
      "hold-out, {{triage_TEMPORAL_Proposed_workload}}% of test calls were flagged (n = {{h4_Proposed_nflag}} versus {{h4_Proposed_nunfl}} unflagged). "
      "The Proposed model's error rate was {{h4_Proposed_errflag}}% for flagged isolates and {{h4_Proposed_errunfl}}% for unflagged ones "
      "(Cochran–Mantel–Haenszel pooled odds ratio {{h4_Proposed_or}} stratified over {{h4_Proposed_strata}} pairs; the odds ratio was "
      "heterogeneous across pairs, so we interpret it as an association and not as a constant effect; Supplementary Table S3B). For LR-A the corresponding error rates were "
      "{{h4_LR-A_errflag}}% and {{h4_LR-A_errunfl}}%. Reviewing only the flagged isolates would cover {{triage_TEMPORAL_Proposed_workload}}% of calls "
      "and contain {{triage_TEMPORAL_Proposed_capture}}% of the Proposed model's errors (a {{triage_TEMPORAL_Proposed_lift}}-fold enrichment). "
      "Under unseen-allele hold-out the flag marked {{triage_NOVEL_Proposed_workload}}% of calls and {{triage_NOVEL_Proposed_capture}}% of the errors "
      "({{triage_NOVEL_Proposed_lift}}-fold enrichment; Supplementary Table S8B). Whether the flag adds anything to the model's own confidence is examined in the section on deployment safeguards."),
("p", "The flag also localises the benefit of the proposed encoding. Among unflagged isolates the Proposed model and LR-A made the same "
      "errors at the same rate under unseen-allele hold-out ({{flagerr_NOVEL_Proposed_un}}% and {{flagerr_NOVEL_LR-A_un}}%), whereas among flagged isolates "
      "the error rate was {{flagerr_NOVEL_Proposed_fl}}% for Proposed and {{flagerr_NOVEL_LR-A_fl}}% for LR-A. Sensitivity for carriers of withheld alleles "
      "was {{carrier_recall_Proposed}} for Proposed, {{carrier_recall_LR-A}} for LR-A and {{carrier_recall_GBT-A}} for GBT-A. Classifying the errors of "
      "the Proposed model (Fig. 5) (Supplementary Table S8A) shows that, under unseen-allele hold-out, {{taxfull_NOVEL_VME_carries_an_unseen_element}}% of errors were "
      "missed resistance in isolates carrying an unseen element and {{taxfull_NOVEL_ME_carries_an_unseen_element}}% were false resistance calls in such isolates. Under "
      "temporal hold-out the largest class ({{taxfull_TEMPORAL_ME_mechanism_present,_isolate_S}}%) was an isolate that carried a catalogue "
      "mechanism for the drug yet tested susceptible, a genotype–phenotype discordance that no genotype-only model can resolve."),
("fig", "fig6_novelty_flag_and_error_taxonomy.png", "Fig. 5",
 "Unseen-element flag and error taxonomy. (A) Error rate of each model for isolates carrying an element unseen in training (flagged) "
 "and other isolates, under temporal and unseen-allele hold-outs. (B) Composition of the Proposed model's errors. Errors are "
 "pooled over all test isolates of the first model seed."),

("h2", "Catalogue rules are more sensitive to unseen alleles but far less specific"),
("p", "The pre-specified catalogue rule (R1: call resistant if the isolate carries any core AMRFinderPlus element annotated "
      "for the drug) had a very major error rate of {{vme_R1_NOVEL}} under unseen-allele hold-out, lower than that of any learned model "
      "(Proposed {{vme_Proposed_NOVEL}}), and recalled all carriers of withheld alleles by construction. This sensitivity came at a major error "
      "rate of {{me_R1_NOVEL}} (Proposed {{me_Proposed_NOVEL}}). Across all isolates, the false resistance calls of the rule came from a few "
      "families that are common in susceptible isolates (descriptive, no hold-out; Supplementary Table S14). Among susceptible isolates that carried a rule element, "
      "<i>bla</i><sub>OXA</sub> and <i>bla</i><sub>ADC</sub> accounted for {{r1fp_Acinetobacter_top2_share}}% of these calls in <i>Acinetobacter</i>; "
      "<i>bla</i><sub>PDC</sub>, <i>oprD</i> and <i>nalC</i> for {{r1fp_Pseudomonas_aeruginosa_top3_share}}% in <i>P. aeruginosa</i>; "
      "the <i>rplV</i> substitution A103V for {{r1fp_Campylobacter_rplV_share}}% in <i>Campylobacter</i> (positive predictive value {{r1fp_Campylobacter_rplV_ppv}}%); and <i>mtrR</i> "
      "for {{r1fp_Neisseria_gonorrhoeae_mtrR_share}}% in <i>N. gonorrhoeae</i> (positive predictive value {{r1fp_Neisseria_gonorrhoeae_mtrR_ppv}}%). "
      "These are chromosomal genes or chromosomal point mutations that the catalogue associates with a drug but that are frequent in susceptible isolates. "
      "A stronger rule baseline added after the main results were seen (R1b, which drops eligible alleles with low training positive "
      "predictive value) narrowed but did not close the gap ({{ba_R1b_NOVEL}} balanced accuracy under unseen-allele hold-out "
      "against {{ba_Proposed_NOVEL}}). Proposed exceeded R1b by {{h5_NOVEL_vs_R1b_hlci}} (unseen alleles; the lower limit is barely above zero) and "
      "{{h5_TEMPORAL_vs_R1b_hlci}} (temporal). A rule calibrated on training data (R2) was much weaker ({{ba_R2_NOVEL}})."),

("h2", "Where the gain concentrates"),
("p", "The gain over LR-A was not uniform (Fig. 6). Under unseen-allele hold-out it was largest for <i>Salmonella</i> "
      "({{spgain_NOVEL_Salmonella}}), <i>S. aureus</i> ({{spgain_NOVEL_Staphylococcus_aureus}}) and <i>E. coli</i>/<i>Shigella</i> "
      "({{spgain_NOVEL_Escherichia_coli_Shigella}}), and smaller for <i>Acinetobacter</i> ({{spgain_NOVEL_Acinetobacter}}), <i>Klebsiella</i> "
      "({{spgain_NOVEL_Klebsiella}}) and <i>P. aeruginosa</i> ({{spgain_NOVEL_Pseudomonas_aeruginosa}}; Supplementary Table S9), among species with at least five pairs; <i>Campylobacter</i> "
      "({{spgain_NOVEL_Campylobacter}}) and <i>N. gonorrhoeae</i> ({{spgain_NOVEL_Neisseria_gonorrhoeae}}) rest on two pairs and one. We did not test why; "
      "intrinsic and chromosomal mechanisms, for which a gene hierarchy carries little information, may contribute more in the latter species. By drug class the mean gain was {{gainclass_NOVEL_aminoglycoside}} for aminoglycosides "
      "({{gainclass_n_NOVEL_aminoglycoside}} pairs), {{gainclass_NOVEL_cephalosporin}} for cephalosporins ({{gainclass_n_NOVEL_cephalosporin}}), "
      "{{gainclass_NOVEL_penicillin_betalactam}} for penicillins ({{gainclass_n_NOVEL_penicillin_betalactam}}), {{gainclass_NOVEL_folate_pathway}} for folate-pathway "
      "inhibitors ({{gainclass_n_NOVEL_folate_pathway}}), {{gainclass_NOVEL_carbapenem}} for carbapenems ({{gainclass_n_NOVEL_carbapenem}}) "
      "and {{gainclass_NOVEL_quinolone}} for quinolones ({{gainclass_n_NOVEL_quinolone}}). The larger values for macrolides, lincosamides "
      "and phenicols rest on one or two pairs each and should not be over-interpreted."),
("fig", "fig8_gain_by_species_and_drug_class.png", "Fig. 6",
 "Gain in balanced accuracy of the Proposed model over LR-A by species and drug class, under unseen-allele (left) and temporal "
 "(right) hold-out. Cells show the mean over species–drug pairs; numbers give the number of pairs."),

("h2", "Deployment safeguards: abstention, conformal prediction and adaptation (exploratory)"),
("p", "The unseen-element flag is binary and says nothing about how reliable an individual call is. We therefore asked whether three standard safeguards make deployment under shift safer, "
      "using the same pair-splits: abstaining on uncertain calls (E4), class-conditional conformal prediction (E5) and adapting the model with a few newly labelled isolates (E6). "
      "The designs, expected outcomes and primary tests were written into the deviation log (D7) and committed before any of the three was run. All three are exploratory; the five primary tests (two, two and one) were "
      "Holm-adjusted within each family."),
("p", "<i>Abstention.</i> Each test isolate received a novelty level (0, no allele-level element absent from training; 1, at least one such element whose gene family or residue site was seen in training; 2, "
      "at least one whose most specific hierarchy node was itself unseen) and a confidence score from the predicted probability. Withholding the 10% of calls with the lowest confidence lowered the balanced error of the calls the "
      "Proposed model kept from {{e4m_NOVEL_Proposed_NONE_100_ber}} to {{e4m_NOVEL_Proposed_CONF_90_ber}} under unseen-allele hold-out and from {{e4m_TEMPORAL_Proposed_NONE_100_ber}} to {{e4m_TEMPORAL_Proposed_CONF_90_ber}} under temporal hold-out, "
      "removing {{e4m_NOVEL_Proposed_CONF_90_cap_err}}% and {{e4m_TEMPORAL_Proposed_CONF_90_cap_err}}% of its errors (random withholding removes 10%; Fig. 7a, b; Table 7). Withholding by novelty level alone was less effective "
      "({{e4m_NOVEL_Proposed_LEVEL_90_ber}} and {{e4m_TEMPORAL_Proposed_LEVEL_90_ber}}; {{e4m_NOVEL_Proposed_LEVEL_90_cap_err}}% and {{e4m_TEMPORAL_Proposed_LEVEL_90_cap_err}}% of errors), and adding the level to the confidence score did not help. "
      "For the Proposed model, the pre-specified combined rule (confidence + 0.5 × level) left slightly more error than confidence alone: the paired difference was {{e4c_NOVEL_Proposed_COMB_l0p5_vs_CONF_90_hlci}} under unseen-allele hold-out "
      "(Holm-adjusted p {{e4c_NOVEL_Proposed_COMB_l0p5_vs_CONF_90_pholm}}) and {{e4c_TEMPORAL_Proposed_COMB_l0p5_vs_CONF_90_hlci}} under temporal hold-out (Holm-adjusted p {{e4c_TEMPORAL_Proposed_COMB_l0p5_vs_CONF_90_pholm}}), "
      "where a positive difference means more error. The differences are about half a percentage point of balanced error, in the same direction in most pairs and unfavourable to the combined rule, so the expectation that the novelty level would add to confidence was not met. "
      "For LR-A and GBT-A the intervals of the same difference included zero (LR-A {{e4c_NOVEL_LR_A_COMB_l0p5_vs_CONF_90_hlci}} and {{e4c_TEMPORAL_LR_A_COMB_l0p5_vs_CONF_90_hlci}}; GBT-A {{e4c_NOVEL_GBT_A_COMB_l0p5_vs_CONF_90_hlci}} and {{e4c_TEMPORAL_GBT_A_COMB_l0p5_vs_CONF_90_hlci}}; Supplementary Table S18C). "
      "The model's own confidence was therefore the better abstention signal, and the novelty flag added nothing to it."),
("p", "Error did not rise steadily with novelty level. For the Proposed model it was {{e4lvl_NOVEL_Proposed_0_err}}%, {{e4lvl_NOVEL_Proposed_1_err}}% and {{e4lvl_NOVEL_Proposed_2_err}}% at levels 0, 1 and 2 under unseen-allele hold-out "
      "({{e4lvl_TEMPORAL_Proposed_0_err}}%, {{e4lvl_TEMPORAL_Proposed_1_err}}% and {{e4lvl_TEMPORAL_Proposed_2_err}}% under temporal hold-out; Supplementary Table S18A). Level 1 was above level 0 under unseen-allele hold-out (pair-level difference "
      "{{e4l_NOVEL_level1_vs_level0_hlci}}) and, less clearly, under temporal hold-out ({{e4l_TEMPORAL_level1_vs_level0_hlci}}), but level 2 was not clearly above level 1 ({{e4l_NOVEL_level2_vs_level1_hlci}} and {{e4l_TEMPORAL_level2_vs_level1_hlci}}). "
      "For the allele-level models the order under unseen-allele hold-out was reversed: error was {{e4lvl_NOVEL_LR_A_1_err}}% (LR-A) and {{e4lvl_NOVEL_GBT_A_1_err}}% (GBT-A) at level 1 and {{e4lvl_NOVEL_LR_A_2_err}}% and {{e4lvl_NOVEL_GBT_A_2_err}}% at level 2. "
      "We did not investigate this. A possible explanation, untested here, is that level 1 is enriched for the withheld catalogue-matched alleles, which an allele-level model misses, whereas level 2 also contains unseen elements of other genes."),
("p", "<i>Conformal prediction.</i> Class-conditional split-conformal sets are meant to contain the true class with a stated probability for each class. We calibrated them at a nominal 90% on a random 25% of the training fold and report means over the {{e5m_NOVEL_LR_A_RAND_mondrian_cov_R_n}} pairs ({{e5_matched_NOVEL}} of {{e5_ps_NOVEL}} pair-splits) for which a shift-simulating calibration set could be built, so that all designs are compared on the same pair-splits. Under unseen-allele hold-out the mean coverage of resistant isolates was "
      "{{e5m_NOVEL_LR_A_RAND_mondrian_cov_R}} for LR-A and {{e5m_NOVEL_Proposed_RAND_mondrian_cov_R}} for Proposed, and {{e5m_NOVEL_LR_A_RAND_mondrian_cov_R_share85}}% and {{e5m_NOVEL_Proposed_RAND_mondrian_cov_R_share85}}% of the pairs reached at least 0.85; "
      "resistant carriers of the withheld alleles were covered in {{e5m_NOVEL_LR_A_RAND_mondrian_cov_R_car}} and {{e5m_NOVEL_Proposed_RAND_mondrian_cov_R_car}} of cases. Under temporal hold-out, coverage of resistant isolates was {{e5m_TEMPORAL_LR_A_RAND_mondrian_cov_R}} and "
      "{{e5m_TEMPORAL_Proposed_RAND_mondrian_cov_R}}. A single threshold for both classes (marginal) covered resistant isolates worse ({{e5m_NOVEL_LR_A_RAND_marginal_cov_R}} for LR-A and {{e5m_NOVEL_Proposed_RAND_marginal_cov_R}} for Proposed under unseen-allele hold-out)."),
("p", "Calibration data that simulate the shift (the unseen-allele procedure applied inside the training fold) raised the coverage of resistant isolates by LR-A to {{e5m_NOVEL_LR_A_SIM_mondrian_cov_R}} (difference from random calibration {{e5c_NOVEL_LR_A_cov_R_SIM_vs_RAND_hlci}}) "
      "and that of carriers to {{e5m_NOVEL_LR_A_SIM_mondrian_cov_R_car}}, but enlarged the sets (mean size {{e5m_NOVEL_LR_A_SIM_mondrian_size}} against {{e5m_NOVEL_LR_A_RAND_mondrian_size}}) and lowered the accuracy of the underlying model "
      "({{e5m_NOVEL_LR_A_SIM_mondrian_ba_base}} against {{e5m_NOVEL_LR_A_RAND_mondrian_ba_base}}), because the simulated carriers leave the training set. For Proposed it made no detectable difference "
      "({{e5c_NOVEL_Proposed_cov_R_SIM_vs_RAND_hlci}}; Holm-adjusted p {{e5c_NOVEL_Proposed_cov_R_SIM_vs_RAND_pholm}}). Under temporal hold-out, calibrating on the most recent 25% of the training fold did not change the coverage of resistant isolates by Proposed "
      "({{e5c_TEMPORAL_Proposed_cov_R_LAST_vs_RAND_hlci}}; Holm-adjusted p {{e5c_TEMPORAL_Proposed_cov_R_LAST_vs_RAND_pholm}}), and no design for either model brought it to the nominal level (range {{e5_temporal_covR_min}} to {{e5_temporal_covR_max}}). "
      "Both pre-specified conformal contrasts were therefore null. The shift-simulating calibration is matched to the unseen-allele design by construction and has no counterpart in practice. "
      "The higher coverage of Proposed than LR-A under random calibration ({{e5cm_NOVEL_RAND_cov_R_hlci}} under unseen-allele hold-out) uses the same procedure for both models and probably reflects the higher accuracy of Proposed under shift, not a better calibration method (we did not test this). "
      "Empty sets, which act as abstentions, were {{e5m_NOVEL_Proposed_RAND_mondrian_p_empty_pct}}% of Proposed calls under unseen-allele hold-out (Supplementary Table S19A)."),
("p", "<i>Adaptation.</i> If a surveillance programme can label a few isolates that carry the new alleles, how fast does an allele-level baseline close the gap? In {{e6_n_pairs}} pairs with at least {{e6_min_carriers}} carriers, we reserved ten carriers of the withheld alleles per draw "
      "({{e6_n_draws}} draws; mean {{e6_mean_carriers}} carriers), added k = 0, 1, 3 or 10 of them to the training set and tested on the remaining isolates (Fig. 7d; Table 7). Balanced accuracy of LR-A rose from {{e6m_LR_A_k0_ba}} to {{e6m_LR_A_k10_ba}}, "
      "that of GBT-A from {{e6m_GBT_A_k0_ba}} to {{e6m_GBT_A_k10_ba}} and that of Proposed from {{e6m_Proposed_k0_ba}} to {{e6m_Proposed_k10_ba}} (GBT-A changed little until k = 10, which we did not investigate); the catalogue rule R1, which does not learn, stayed at {{e6m_R1_k0_ba}}. "
      "Recall of resistant carriers rose from {{e6m_LR_A_k0_car_recall_pct}}% to {{e6m_LR_A_k10_car_recall_pct}}% for LR-A, from {{e6m_GBT_A_k0_car_recall_pct}}% to {{e6m_GBT_A_k10_car_recall_pct}}% for GBT-A and from {{e6m_Proposed_k0_car_recall_pct}}% to {{e6m_Proposed_k10_car_recall_pct}}% for Proposed. "
      "The gain of Proposed over LR-A therefore fell from {{e6gain_k0}} to {{e6gain_k10}}. The pre-specified primary contrast, the gain at k = 0 minus the gain at k = 10, was {{e6_primary_hlci}} "
      "(Holm-adjusted p {{e6_primary_pholm}}; wins/ties/losses {{e6_primary_wtl}}, a win being a pair with a larger gain at k = 0). The gain at k = 10 remained positive ({{e6c_LR_A_k10_hlci}}), and no tested k brought LR-A within 0.01 balanced accuracy of Proposed "
      "(Supplementary Table S20). The carriers were drawn at random from all withheld alleles, which is more favourable to the baseline than labelled carriers of a single new allele."),
("table", "table7"),
("fig", "fig9_deployment_safeguards.png", "Fig. 7",
 "Deployment safeguards (exploratory). (a, b) Balanced error of the calls retained after withholding the 10% of calls chosen by each rule, under unseen-allele (a) and temporal (b) hold-out. "
 "(c) Mean coverage of resistant isolates by class-conditional conformal sets under random, shift-simulating and most-recent calibration; the dashed line is the nominal 0.90. "
 "(d) Balanced accuracy when k labelled carriers of the withheld alleles are added to the training set. Points are means over species–drug pairs; intervals and tests are in Supplementary Tables S18–S20."),

("h2", "Robustness, cross-species and cross-programme transfer"),
("p", "Perturbation experiments (Supplementary Table S5, Fig. S1) showed Proposed to be at least as accurate as LR-A in every "
      "setting. Randomly removing 30% of the detected elements at test time, to simulate missed detections, cost all learned models about 0.10 balanced accuracy "
      "(Proposed {{rob_element_dropout_GROUP_0.3_Proposed}} and LR-A {{rob_element_dropout_GROUP_0.3_LR-A}} under cluster-disjoint splits). With 10% of the "
      "training data, Proposed retained {{rob_train_size_GROUP_0.1_Proposed}} (GROUP) and {{rob_train_size_TEMPORAL_0.1_Proposed}} (TEMPORAL) against "
      "{{rob_train_size_GROUP_0.1_LR-A}} and {{rob_train_size_TEMPORAL_0.1_LR-A}} for LR-A. Flipping 10% of the training labels reduced temporal balanced accuracy to "
      "{{rob_label_noise_TEMPORAL_0.1_Proposed}} (Proposed) and {{rob_label_noise_TEMPORAL_0.1_LR-A}} (LR-A)."),
("p", "Two exploratory shifts (Fig. S2) went beyond what the hierarchy features were designed for. Holding out one surveillance bioproject at a time "
      "({{rob_bioproject_BIOPROJECT_all_n}} pairs) gave {{rob_bioproject_BIOPROJECT_all_Proposed}} for Proposed against "
      "{{rob_bioproject_BIOPROJECT_all_LR-A}} for LR-A and {{rob_bioproject_BIOPROJECT_all_R1}} for R1. Training on other species and testing "
      "on a held-out species (leave-one-species-out; {{rob_loso_LOSO_all_n}} species–drug units) gave {{rob_loso_LOSO_all_Proposed}} for "
      "Proposed, {{rob_loso_LOSO_all_LR-A}} for LR-A and {{rob_loso_LOSO_all_R1}} for the catalogue rule R1. Proposed thus improved on LR-A "
      "(difference {{rob_loso_LOSO_all_diffLRA}}) but did not exceed R1 ({{rob_loso_LOSO_all_diffR1}}; adjusted p = {{rob_loso_LOSO_all_pbhR1}}), "
      "consistent with an earlier benchmark in which a rule-based tool handled divergent genomes better than machine-learning methods [[hu2024]]."),
("p", "Fitting Proposed ({{eff_Proposed_params}} parameters) took {{eff_Proposed_fit}} s on one CPU thread (median of three fits; single 80/20 split of the <i>E. coli</i>–ampicillin pair), against "
      "{{eff_LR-A_fit}} s for LR-A, {{eff_GBT-A_fit}} s for GBT-A, {{eff_RF-A_fit}} s for RF-A and {{eff_MLP-A_fit}} s for MLP-A. Its peak resident memory above that of a process that only "
      "loaded the data was {{eff_Proposed_mem}} MB (MLP-A, {{eff_MLP-A_mem}} MB), which is below the resolution of this measurement. Across training sets from {{scal_Proposed_n_lo}} to {{scal_Proposed_n_hi}} isolates, the fit time of Proposed rose from "
      "{{scal_Proposed_fit_lo}} s to {{scal_Proposed_fit_hi}} s, between {{scal_ratio_min}} and {{scal_ratio_max}} times that of LR-A at each size (Supplementary Tables S6A, S6B). Energy use was not measured."),

("h1", "DISCUSSION"),
("p", "Random cross-validation hides the main weakness of allele-level resistance predictors. In our benchmark, logistic regression, "
      "gradient-boosted trees, random forests and a small neural network all lost accuracy when tested on later isolates, and lost the most "
      "when the test isolates carried alleles absent from training, mostly as missed resistance. Encoding each element together with its place in the "
      "AMRFinderPlus hierarchy and its drug class let a linear model use what it had learned about the gene family and class, and reduced the loss, "
      "most clearly under unseen-allele hold-out. Because the ablation shows that a model with no allele-level features performs as well under "
      "shift, we conclude that the information in the hierarchy and class annotations, not the allele masking designed to promote its use, "
      "is the main source of benefit. Masking contributed at most a very small increment, seen under unseen-allele hold-out and not clearly under temporal hold-out; it is cheap, but it is not essential."),
("p", "This is the mechanism one would expect. A new variant inherits the family-level and class-level evidence that the training data hold for its relatives, "
      "whereas an allele-level indicator for it has no training signal. Three observations support this explanation. Shuffling the annotations removed the gain, so it "
      "is not a feature-count or regularisation effect; more than half of the unseen elements belonged to a family or site already present in training ({{cov_NOVEL_fam}}% under unseen-allele and {{cov_TEMPORAL_fam}}% under temporal hold-out); and the gain was "
      "concentrated in isolates carrying unseen elements and absent among the others. Among species with at least five pairs, it was also largest in <i>Salmonella</i>, <i>S. aureus</i> and <i>E. coli</i>/<i>Shigella</i> and smallest in <i>Acinetobacter</i>, <i>Klebsiella</i> and "
      "<i>P. aeruginosa</i>. These patterns are descriptive and we did not test the mechanism directly. A pair-level dose–response analysis (post hoc) agrees for the controlled design: the gain over LR-A under unseen-allele hold-out increased with the share of unseen elements whose family or site had been seen in training (Spearman ρ = {{e3_NOVEL_family_rho}}, {{e3_NOVEL_family_n}} pairs, unadjusted p = {{e3_NOVEL_family_p}}) but not with the share whose class had been seen (ρ = {{e3_NOVEL_class_rho}}); under temporal hold-out there was no such relation (ρ = {{e3_TEMPORAL_family_rho}}, p = {{e3_TEMPORAL_family_p}}), so relatedness explains the unseen-allele gain better than the small temporal gain, for which we have no demonstrated mechanism. In particular, hierarchy features can only help for elements that are in the catalogue; a resistance gene that AMRFinderPlus "
      "does not know cannot be encoded, and the catalogue annotations themselves encode curators' decisions."),
("p", "Our results complement, and do not replace, catalogue-based and rule-based prediction. The rule R1 had the lowest "
      "very major error rate for unseen alleles and the best cross-species transfer, but it paid for this with many false resistance calls. The hierarchy "
      "model sits between the two: it retains most of the recall of the rule for carriers of unseen alleles ({{carrier_recall_Proposed}} versus 1.00 "
      "by construction) at a major error rate ({{me_Proposed_NOVEL}}) close to that of LR-A. We caution that this recall was measured for "
      "alleles that match the drug's a-priori mechanism, by design the hardest case for an allele-level model and the one in which hierarchy "
      "features should help most. The unseen-allele gain should therefore be read as an upper-range estimate for catalogue-matched alleles, and the "
      "temporal gain over a tuned allele-level model, about one percentage point, as a more cautious estimate of what might be expected in routine surveillance."),
("p", "The unseen-element flag is a practical by-product: error rates were several-fold higher in flagged isolates. It is a weaker guide to which calls to distrust than the model's own confidence, however. "
      "The flagged subset is large under temporal shift ({{triage_TEMPORAL_Proposed_workload}}% of calls) and captured only {{triage_TEMPORAL_Proposed_capture}}% of errors, because many errors involve known mechanisms and phenotype–genotype discordance, "
      "and in the safeguard analyses abstaining on confidence removed more error than abstaining on novelty level ({{e4m_NOVEL_Proposed_CONF_90_cap_err}}% against {{e4m_NOVEL_Proposed_LEVEL_90_cap_err}}% of errors under unseen-allele hold-out), "
      "while the combination did not improve on confidence. We therefore recommend confidence-based abstention, with the flag reserved for reporting which isolates carry elements the model has not seen. "
      "Conformal prediction did not provide the stated coverage under shift for either model, as expected when the test data are not exchangeable with the calibration data; only a calibration set that already contained simulated unseen alleles raised the coverage of an allele-level model, and the Proposed model did not need it under unseen-allele hold-out "
      "(coverage {{e5m_NOVEL_Proposed_RAND_mondrian_cov_R}} with random calibration), while no tested design repaired the temporal shortfall. A few labelled carriers narrowed the advantage of the hierarchy encoding but left it positive ({{e6c_LR_A_k10_hlci}} at ten carriers), "
      "so hierarchy features and sample-efficient updating are complementary. Conformal prediction has been used for patient-level resistance prediction [[indadiaz2026]]; to our knowledge this is its first evaluation, together with abstention and adaptation, for genotype-based prediction under unseen-allele and temporal shift, "
      "and our search for these three safeguards was limited to titles and abstracts in PubMed, OpenAlex and arXiv (queries and hits are in the review evidence of the submission package)."),
("p", "The models are research tools for studying robustness and are not a diagnostic or a substitute for phenotypic susceptibility testing. Even the best model made major errors "
      "(very major error rate {{vme_Proposed_NOVEL}} under unseen-allele hold-out, and {{vme_Proposed_TEMPORAL}} under temporal hold-out) that would be unacceptable for stand-alone use in individual patient management, "
      "and the data are retrospective surveillance isolates, not a clinical cohort. The practical use we envisage is at population level, to monitor whether a genotype-based predictor is still reliable, and to choose which isolates to send for confirmatory phenotypic testing."),
("h2", "Limitations"),
("p", "(i) Collection year is confounded with surveillance programme and sequencing practice, so the temporal split measures a mixture of "
      "temporal and programme shift; a leave-one-bioproject-out analysis is reported but is exploratory. (ii) Phenotypes are laboratory-reported "
      "calls obtained with heterogeneous methods and breakpoints (which have changed over time), and the genotypes were produced by {{dbver_n}} AMRFinderPlus database versions released between {{dbver_min}} and {{dbver_max}} (version date and collection year are weakly correlated, Spearman ρ = {{dbver_rho_year}}), so a renamed or newly added allele can appear as “unseen” for a reason that is not biological. (iii) Unseen alleles were "
      "simulated by withholding catalogue-matched alleles, not by sequencing a new cohort; the sampling of candidate alleles (carried by at least five isolates and by at most 10% of "
      "the pair's isolates) is a design choice, and the results may not carry over to very rare or entirely novel genes. Because the withheld alleles are matched to the drug's expected mechanism, the drug-relevant class annotation of a withheld allele was almost always present in training "
      "({{cov_NOVEL_cls}}% of occurrences), so this design does not test entirely new mechanisms or classes; a whole-family hold-out (Results) removed the family node and the gain shrank ({{e2c_NOVELFAM_Proposed_vs_LR-A_hl}}) but persisted, yet no experiment withheld a whole drug class or a mechanism unrelated to anything seen in training. (iv) Pairs sharing a species are not "
      "independent; we therefore report clustered intervals and mixed-model, one-pair-per-class and leave-one-species-out sensitivity analyses, and the temporal comparison "
      "with LR-A is not robust to the one-pair-per-class analysis. With only eight species clusters, cluster-bootstrap intervals may be too narrow, and the number of pairs is not the effective sample size. (v) Hyper-parameters of the main analysis were fixed in advance; tuning by inner cross-validation did not change the conclusions, but a wider search, a different learner or a comparison with published prediction tools could narrow the gaps, as the "
      "sensitivity to C suggests for temporal hold-out. (vi) Several analyses (R1b, regularisation sensitivity, tuned baselines, whole-family hold-out, dose–response, mixed model, error analysis, "
      "robustness) were added after inspecting the main results and are labelled exploratory. (vii) The analysis is retrospective and binary, with "
      "intermediate categories excluded, and uses public surveillance data from eight bacterial groups. It is not a clinical validation, and no "
      "independent external data set was available beyond the held-out bioprojects. (viii) For test isolates whose allele-level genotype also occurs in the training set, a majority-phenotype lookup was wrong for {{leak_RAND_err}}–{{leak_TEMPORAL_err}}% "
      "(Results), so part of the error reflects genotype–phenotype discordance or phenotyping noise that no genotype-only model can resolve. (ix) The genotype lists do not record whether an element is plasmid-borne or chromosomal, its copy number or its expression, and "
      "elements are detected in assemblies, so partial or collapsed assemblies can hide or mis-assign them; the hierarchy features encode what the catalogue says about an element, not the genetic context that may modulate its effect. "
      "(x) The species groups are as defined by Pathogen Detection and are not strictly single species, and the numbers of isolates differ widely between groups (Table 1), so unweighted averages over pairs are not averages over isolates; the isolate-weighted sensitivity analysis addresses this. "
      "(xi) The safeguard analyses (E4–E6) are exploratory, were specified before they were run but after the main results were known, and use the first model seed only. The shift-simulating calibration is matched to the unseen-allele design by construction; the novelty levels depend on the AMRFinderPlus hierarchy and ignore the genetic background; "
      "in E6 the labelled carriers are drawn at random from all withheld alleles and one reserved set is used per draw; and conformal coverage is reported as a mean over pairs and says nothing about any single pair. "),
("h2", "Conclusion"),
("p", "Genome-based resistance predictors should be evaluated under the shifts they will meet, namely time, lineage and new alleles, and not only under random "
      "splits. A hierarchy-aware encoding of resistance elements is a simple, cheap and interpretable way to reduce the loss under these shifts, with no cost on familiar "
      "data. Abstaining on the model's own confidence is a better safeguard than flagging unseen elements, conformal prediction sets did not deliver their nominal coverage of resistant isolates under shift unless "
      "the calibration data simulated it, and a few labelled isolates narrow but do not remove the advantage of the hierarchy encoding. Catalogue rules remain a "
      "useful complement when sensitivity to new alleles or transfer to a new species is the priority."),

("h1", "MATERIALS AND METHODS"),
("h2", "Study design and pre-specification"),
("p", "The hypotheses, data inclusion rule, splits, models, metrics and statistical tests were written into a protocol "
      "(experiments/PROTOCOL.md in the code package) and committed before any model was evaluated. Every later change, "
      "including debugging runs whose output was seen and analyses added after the main results, is recorded in a "
      "deviations log (experiments/DEVIATIONS.md). The confirmatory family comprises two hypotheses (H1, unseen-allele hold-out; H2, temporal "
      "hold-out), each tested for Proposed against LR-A, GBT-A and R1 (six tests, Holm-corrected). Equivalence on familiar data (H3), the "
      "association between the unseen-element flag and error (H4), the comparison with catalogue rules (H5), the ablation and the robustness experiments are "
      "exploratory, as are the abstention, conformal and adaptation analyses (E4–E6), whose designs and primary tests were committed to the deviation log (D7) before they were run."),
("h2", "Data"),
("p", "We downloaded the NCBI Pathogen Detection AMR metadata files (latest_snps; retrieved 2026-12-15) for <i>Escherichia coli</i>/<i>Shigella</i>, "
      "<i>Salmonella</i>, <i>Klebsiella</i>, <i>Campylobacter</i>, <i>Staphylococcus aureus</i>, <i>Pseudomonas aeruginosa</i>, <i>Acinetobacter</i> and "
      "<i>Neisseria gonorrhoeae</i> together with the AMRFinderPlus database release 2026-10-29.1 reference files. Species groups follow Pathogen Detection: the Acinetobacter group is "
      "essentially <i>A. baumannii</i> ({{comp_Acinetobacter_Acinetobacter_share}}% of isolates), the Klebsiella group is mostly <i>K. pneumoniae</i> ({{comp_Klebsiella_Klebsiella_share}}%; the rest includes <i>K. aerogenes</i> and <i>K. quasipneumoniae</i>) and the "
      "<i>E. coli</i>/<i>Shigella</i> group is {{comp_Escherichia_coli_Shigella_Escherichia_share}}% <i>E. coli</i>. <i>Enterococcus faecium</i> and <i>Streptococcus pneumoniae</i> were also downloaded but had only "
      "{{excl_Enterococcus_faecium_sir}} and {{excl_Streptococcus_pneumoniae_sir}} isolates with phenotype data, below the inclusion threshold, and contribute no pairs. Genotype tokens come from "
      "the AMR_genotypes field and phenotypes from the AST_phenotypes field. Resistant calls were coded 1 and susceptible calls 0; intermediate, "
      "susceptible-dose-dependent and non-categorical calls were excluded, and drugs with conflicting repeated calls for an isolate were dropped. "
      "Duplicate assemblies and BioSamples were collapsed to one record. A species–drug pair was eligible if it had at least 400 labelled isolates "
      "and at least 50 in the minority class; this rule was fixed before any model was run and yielded {{n_pairs}} pairs. The Pathogen Detection "
      "SNP cluster of each isolate defined its leakage group; isolates without a cluster were singleton groups. A compressed snapshot of the "
      "raw extracts is part of the code package so that all results can be re-derived from identical input."),
("h2", "Multi-resolution features"),
("p", "Each token in the genotype list is an AMRFinderPlus element (acquired gene, point mutation, partial or internal-stop hit). For each token "
      "we generated features at three levels. The allele level (A) is the exact token with its status. The hierarchy level (H) contains the ancestors of "
      "the element in the AMRFinderPlus reference gene hierarchy (for example CTX-M-15, CTX-M, class A β-lactamase) and, for point mutations, the "
      "residue site (such as <i>gyrA</i> codon 83) and the gene. The class level (K) contains the class and subclass annotations of the "
      "catalogue (for example CEPHALOSPORIN and BETA-LACTAM). Partial hits use separate namespaces at levels H and K, so that a truncated element is "
      "not confounded with an intact one. Feature vocabularies were fit on the training fold only. Elements absent from training were dropped at test time, "
      "which mimics a deployed model."),
("h2", "Formal definition of the Proposed model"),
("p", "Let <i>E</i><sub><i>i</i></sub> be the set of elements detected in isolate <i>i</i>, H(<i>e</i>) the set of hierarchy nodes of element <i>e</i> (its ancestors in the reference gene hierarchy and, for point mutations, the residue site and the gene) and K(<i>e</i>) its class and subclass annotations. "
      "The three feature blocks of isolate <i>i</i> are"),
("eq", "<i>x</i><sup>A</sup><sub><i>ia</i></sub> = I(<i>a</i> ∈ <i>E</i><sub><i>i</i></sub>),  <i>x</i><sup>H</sup><sub><i>ih</i></sub> = I(∃ <i>e</i> ∈ <i>E</i><sub><i>i</i></sub>: <i>h</i> ∈ H(<i>e</i>)),  <i>x</i><sup>K</sup><sub><i>ik</i></sub> = I(∃ <i>e</i> ∈ <i>E</i><sub><i>i</i></sub>: <i>k</i> ∈ K(<i>e</i>))", "1"),
("p", "where I(·) is the indicator function and <i>x</i><sub><i>i</i></sub> is the concatenation of the three blocks restricted to features with at least one occurrence in the training fold. "
      "Allele masking creates <i>K</i> − 1 extra copies of the training set in which every non-zero allele-level entry is dropped independently,"),
("eq", "<i>x̃</i><sup>(1)</sup><sub><i>i</i></sub> = <i>x</i><sub><i>i</i></sub>;  <i>x̃</i><sup>(<i>r</i>)A</sup><sub><i>ia</i></sub> = <i>m</i><sup>(<i>r</i>)</sup><sub><i>ia</i></sub> <i>x</i><sup>A</sup><sub><i>ia</i></sub>,  <i>m</i><sup>(<i>r</i>)</sup><sub><i>ia</i></sub> ~ Bernoulli(1 − <i>p</i>),  <i>r</i> = 2, …, <i>K</i>", "2"),
("p", "with the H and K entries of every copy left unchanged. The classifier is the L2-regularised logistic regression"),
("eq", "(<i>ŵ</i>, <i>b̂</i>) = argmin ½‖<i>w</i>‖² + <i>C</i> (1/<i>K</i>) Σ<sub><i>r</i>=1</sub><sup><i>K</i></sup> Σ<sub><i>i</i>=1</sub><sup><i>n</i></sup> <i>c</i><sub><i>y</i><sub><i>i</i></sub></sub> log(1 + exp(−<i>s</i><sub><i>i</i></sub>(<i>w</i>·<i>x̃</i><sup>(<i>r</i>)</sup><sub><i>i</i></sub> + <i>b</i>)))", "3"),
("p", "where <i>s</i><sub><i>i</i></sub> = 2<i>y</i><sub><i>i</i></sub> − 1, <i>y</i><sub><i>i</i></sub> = 1 for a resistant isolate, and <i>c</i><sub><i>y</i></sub> = <i>n</i>/(2<i>n</i><sub><i>y</i></sub>) are balanced class weights. "
      "The factor 1/<i>K</i> gives the replicated set the same total weight as the original, so that <i>C</i> has the same meaning as for the unmasked model LR-A. At test time an isolate is called resistant if the predicted probability "
      "1/(1 + exp(−(<i>ŵ</i>·<i>x</i> + <i>b̂</i>))) is at least 0.5, computed on the clean (unmasked) features. LR-A is the special case with the A block only and <i>K</i> = 1, and LR-H uses the H and K blocks only."),
("h2", "Models"),
("p", "The proposed model is a logistic regression (L2, C = 1, balanced class weights) on A + H + K features trained with allele masking. "
      "The training set is replicated five times (one clean copy and four copies), each non-zero allele-level entry of a copy is zeroed with probability p = 0.3, "
      "hierarchy and class entries are kept, and each copy receives a sample weight of 1/5 so that the effective regularisation matches LR-A. "
      "The aim is to force the classifier to place weight on the shared H and K features instead of on single alleles; the construction follows the "
      "logic of dropout [[srivastava2014]] applied to the input features. Comparators were: R1, a catalogue rule with an a-priori drug-to-mechanism table "
      "(an isolate is resistant if it carries a complete, core-scope AMRFinderPlus element annotated with a subclass mapped to the drug; partial and truncated hits do not count); R2, a rule whose "
      "tokens are kept if their training positive predictive value is ≥0.5 and support ≥5; LR-A (logistic regression on A); random forest "
      "(RF-A; 200 trees); LightGBM [[ke2017]] (GBT-A; 200 trees, 15 leaves, learning rate 0.05, at least 5 samples per leaf, row and column sub-sampling 0.9, balanced class weights); a one-hidden-layer network (MLP-A; 64 units, dropout 0.2, 40 epochs of Adam with learning rate 0.001, weight decay 0.0001 and batch size 256 and a class-balanced loss; PyTorch [[paszke2019]]); LR-H (H + K only); and GBT-MR (LightGBM on A + H + K). "
      "Logistic regression used scikit-learn [[pedregosa2011]]. Table 2 lists all models and feature sets. The decision threshold was 0.5 for every probabilistic "
      "model. Ablation variants and the exploratory baseline R1b are defined in the Supplement."),
("h2", "Evaluation regimes"),
("p", "RAND is five-fold stratified cross-validation. GROUP is five-fold stratified group cross-validation with SNP-cluster groups, repeated twice with different "
      "seeds, so that no cluster appears in both training and test. TEMPORAL trains on isolates collected up to a cutoff year and tests on later isolates; the "
      "cutoff is the year at which the cumulative share of the pair's isolates is closest to 0.70 (isolates without a collection year are excluded), and a pair is retained if the training and test sets each hold at least 30 isolates, "
      "with at least 10 in the minority class. NOVEL is a controlled unseen-allele hold-out. For each pair, candidate alleles are core elements whose catalogue subclass "
      "matches the drug's a-priori mechanism table and that are carried by at least five isolates and by at most 10% of the pair's isolates; 30% of the candidates (at least two) are withheld, and all isolates "
      "that carry a withheld allele are assigned to the test set together with 20% of the remaining isolates, so that the training set holds no withheld allele. "
      "Eight seeds were drawn for each pair, and a draw was skipped if fewer than 10 isolates carried a withheld allele, if fewer than 50 isolates remained for training and control, or if the training or test set held fewer than 10 isolates of the minority class. In the exploratory BIOPROJECT "
      "regime, bioprojects holding at least 10% of the pair's labelled isolates were held out one at a time, if the test set then held at least 30 isolates with at least 10 in the minority class. In the exploratory leave-one-species-out (LOSO) "
      "regime, for drugs with qualifying pairs in at least three species, one species was held out and the others pooled on a shared feature space (no species indicator). Test isolates "
      "that carry at least one allele-level element absent from the training fold were flagged as carrying an unseen element (the unseen-element flag)."),
("h2", "Metrics"),
("p", "The primary metric is balanced accuracy, the mean of sensitivity and specificity [[brodersen2010]], with resistance as the positive class. Secondary metrics were the Matthews "
      "correlation coefficient [[chicco2020]], macro-F1, area under the ROC and precision–recall curves, the Brier score, and the 10-bin expected calibration "
      "error [[guo2017]]; because the learned models use balanced class weights and were not recalibrated, Brier and calibration values describe uncorrected probabilities. Following the usual convention for susceptibility testing, the very major error rate (VME) is the share of resistant isolates predicted susceptible and "
      "the major error rate (ME) is the share of susceptible isolates predicted resistant. The unit of analysis is the species–drug pair, with metrics "
      "averaged over seeds and splits. Reported intervals for means are 95% intervals from a two-stage bootstrap that resamples species and then pairs within species "
      "[[cameron2008]]."),
("h2", "Statistical analysis"),
("p", "Paired comparisons used the two-sided Wilcoxon signed-rank test [[wilcoxon1945]], the matched-pairs rank-biserial correlation as effect size [[kerby2014]], and the Hodges–Lehmann median "
      "difference [[hodges1963]] with a 10,000-resample species-clustered bootstrap interval. The six confirmatory p-values were Holm-adjusted [[holm1979]]; exploratory p-values were adjusted by "
      "the Benjamini–Hochberg procedure [[benjamini1995]] within each family. Sensitivity analyses retained one pair per species and drug class (the one with the most labelled isolates; classes defined a priori in "
      "config/drug_classes.yaml) and fitted a linear mixed model with a species random intercept. Equivalence on familiar data (H3) used two one-sided Wilcoxon signed-rank tests on the paired differences, a rank-based version of the two one-sided tests procedure [[schuirmann1987]], with a margin of ±0.02 balanced "
      "accuracy. The association between the unseen-element flag and error (H4) was assessed with the Cochran–Mantel–Haenszel test [[mantel1959]] stratified by pair, with a Breslow–Day test for heterogeneity. "
      "Individual pairs were compared with the exact McNemar test [[mcnemar1947]] on pooled out-of-fold predictions. Error classes were assigned in a fixed priority order: flagged "
      "isolates first, then isolates for which the catalogue rule R1 predicts resistance, then the rest."),
("h2", "Negative control and mechanistic checks (exploratory)"),
("p", "For the negative control, the H and K feature sets were randomly permuted among the elements that carry any (fixed seed), so that every element received the hierarchy and class annotation of another element, "
      "and LR-H and Proposed were re-run on identical splits. To quantify coverage, for every test isolate that carried an element absent from the training fold we checked whether the element's most specific hierarchy node "
      "(gene family, or residue site for point mutations), any of its hierarchy ancestors, or its class or subclass annotation had been observed in the training fold. For the family-level recall, the withheld alleles of every "
      "unseen-allele draw were assigned to a gene family (the gene, for point mutations), and the share of resistant carriers predicted resistant was computed for Proposed, LR-A, GBT-A and R1. To see which elements make the catalogue rule R1 call susceptible isolates resistant, every allele that satisfies the rule for a drug was "
      "counted among the susceptible and resistant isolates of the pair that carried it (all isolates, no split), and the counts were aggregated to gene family; an isolate that carries two rule elements is counted for each. As a sensitivity analysis, "
      "the paired difference between Proposed and LR-A was also averaged with weights proportional to the pair's test-set size, with a species-clustered bootstrap interval."),
("h2", "Tuned baselines and whole-family hold-out (exploratory)"),
("p", "Tuned baselines. For the TEMPORAL and NOVEL splits, LR-A, GBT-A and Proposed were refitted with hyper-parameters chosen inside the training set by three-fold stratified cross-validation on balanced accuracy "
      "(C in {0.1, 0.3, 1, 3, 10} for logistic regression and Proposed, with masking probability and replication unchanged; four LightGBM configurations of 7–31 leaves, 100–400 trees, learning rate 0.03–0.1 and 5–10 samples per leaf; one model seed). "
      "Whole-family hold-out. For each pair, candidate families were the most specific hierarchy node (gene family, or residue site for point mutations) of core elements whose subclass matches the drug's a-priori mechanism and that "
      "were carried by at least five isolates and at most 25% of the pair's isolates; at least three candidate families were required, 30% of them (at least one) were withheld, every allele of a withheld family was removed from training and all "
      "carrier isolates were assigned to the test set together with 20% of the remaining isolates, with eight seeds per pair and the same skip rules as for the allele-level design. "
      "R1, LR-A, GBT-A, LR-H, GBT-MR and Proposed were run without tuning. Dose–response. For each pair, the gain of Proposed over LR-A was related to the share of unseen-element occurrences whose family or site, any hierarchy ancestor or class had been seen in training "
      "by Spearman rank correlation. All three analyses were defined after the main results were seen (deviation log, D5); p-values are unadjusted or Benjamini–Hochberg adjusted within the family and are descriptive."),
("h2", "Deployment safeguards (exploratory)"),
("p", "Abstention (E4). The novelty level of a test isolate was 0 if it carried no allele-level element absent from the training fold, 1 if it carried at least one such element whose most specific hierarchy node (gene family or residue site) occurred in training, "
      "and 2 if at least one such element had an unseen or missing node. The uncertainty score was confidence, 1 − |2p − 1|, with p the predicted probability of resistance; the combined score added λ × level to it (λ = 0.5 pre-specified; 0.25, 1 and 2 as sensitivity analyses). "
      "In each pair-split the 10% (and 20%) of test calls with the highest score were withheld, with ties broken by a seeded random key, and the balanced error of the retained calls was computed; random withholding is the mean of 20 draws. "
      "A second level variable counted only unseen core elements with a drug-table subclass (the 'drug-relevant' rules in Supplementary Table S18B). Pairs were the unit of analysis. The primary contrasts compared the combined rule with confidence alone for the Proposed model in each regime (two tests, Holm). "
      "Conformal prediction (E5). Per pair-split the training fold was divided into a proper training set and a calibration set. The non-conformity score was one minus the predicted probability of the true class, and the threshold was the finite-sample quantile at level ⌈(n + 1)(1 − α)⌉/n, α = 0.10, "
      "computed separately for each class (class-conditional, or Mondrian) and set to infinity when a class had fewer than nine calibration isolates; a single threshold on all calibration isolates (marginal) was run as an ablation. Calibration sets were a stratified random 25% of the training fold (RAND), "
      "the withheld-allele procedure of the NOVEL regime applied inside the training fold with seed 0 (SIM; random calibration was used where no such split was feasible, and the comparison is restricted to pair-splits where it was) and, for TEMPORAL only, the most recent 25% (LAST). "
      "LR-A and Proposed were refitted on the proper training set. The primary contrasts, for Proposed, were the coverage of resistant isolates with SIM minus RAND under unseen-allele hold-out and LAST minus RAND under temporal hold-out (two tests, Holm). "
      "Adaptation (E6). For pair-draws of the unseen-allele design with at least 15 carriers, ten carriers were reserved by a seeded draw; the test set was the original test set minus the reserved carriers, and k = 0, 1, 3 or 10 of the reserved carriers were added to the training set before LR-A, GBT-A and Proposed were refitted "
      "(R1 as a fixed reference). The primary contrast was the gain of Proposed over LR-A at k = 0 minus that at k = 10, per pair. All three analyses use the first model seed. Intervals are species-clustered bootstrap intervals; all comparisons are paired over pairs, with Hodges–Lehmann differences as for the main analysis, "
      "Holm adjustment within the primary family of each experiment and Benjamini–Hochberg adjustment of the remaining comparisons (deviation log, D7). The Wilcoxon p-values ignore the clustering of pairs within species and are anti-conservative, so the clustered intervals are the more cautious summary."),
("h2", "Robustness, efficiency and leakage audit"),
("p", "Robustness experiments, under GROUP and TEMPORAL splits, randomly flipped 5% or 10% of training labels, removed 10% or 30% of the detected elements at test time, trained on 10%, 25% or 50% of the training data, "
      "or down-sampled the minority class to 50% or 20%. They covered R1, LR-A, GBT-A and Proposed. The leakage audit counted, for each regime, the share of test "
      "isolates with a same-cluster isolate in the training set and the share with an identical allele-level genotype vector, and the agreement in phenotype between "
      "such pairs. Fit times and memory were measured on one thread for one pair (<i>E. coli</i>, ampicillin)."),
("h2", "Software and reproducibility"),
("p", "All results were produced by a single entry point (run_all.py, with quick and full modes) on a 4-core CPU with Python 3.13 (package versions are "
      "pinned in requirements.txt). Random seeds are fixed in the configuration, and the feature vocabulary is built in sorted order so that results do not depend on Python's hash seed. "
      "An earlier complete run, in which the column order of the feature matrix (and therefore which alleles were withheld in the unseen-allele draws) depended on the hash seed, was replaced by the deterministic run reported here, "
      "a decision recorded before the new results were inspected (experiments/DEVIATIONS.md, D4). The two runs agreed closely: the largest difference in mean balanced accuracy was {{rr_max_abs_mean_ba_change_nonnovel}} in the regimes without withheld alleles and {{rr_max_abs_mean_ba_change_novel}} under unseen-allele hold-out, "
      "the largest change in a confirmatory Hodges–Lehmann difference was {{rr_max_hl_change}}, and the per-pair differences between Proposed and LR-A were correlated at r = {{rr_NOVEL_corr}} (unseen alleles) and {{rr_TEMPORAL_corr}} (temporal) between runs (Supplementary Table S16). "
      "A complete re-run of every stage in a fresh clone first reproduced all compared result files (CSV and JSON) except one exploratory experiment (element dropout in the robustness analysis), which showed the same hash-order dependence; it was corrected and re-run together with everything derived from it (D6), "
      "and a complete re-run of the corrected code in a second fresh clone under a different hash seed then reproduced every compared result file to within 1e-9 (final audit in the submission package). The stages for the safeguard analyses (E4–E6) were added later and were re-run on their own in a third fresh clone under another hash seed, which reproduced their six result files to within 1e-9 and the novelty-level table exactly; they were not part of the complete re-run. "
      "Every number reported in this paper is read from a machine-generated result file, and a claim-to-source map is provided with the submission package."),
("h1", "DATA AND CODE AVAILABILITY"),
("p", "The input data are public NCBI Pathogen Detection and AMRFinderPlus files; the compressed snapshot used here, all source code, configuration, protocol and "
      "deviations log, unit tests, raw per-split results, statistics and figures are provided in the submission package. A public repository with a persistent identifier "
      "will be created before publication [authors to complete]."),
("h1", "ETHICS, FUNDING AND COMPETING INTERESTS"),
("p", "This study used only publicly available, de-identified surveillance metadata. [Funding, competing-interest and author-contribution statements to be completed by the authors.] [AI-assistance disclosure to be completed by the authors: the experiments, code and first draft of this manuscript were produced with an AI coding agent; the authors must verify the work, take responsibility for it and describe the assistance as the journal's policy requires.]"),
]

# ---------------------------------------------------------------------------------------------------------------
TABLE_CAPTIONS = {
    "table1": "Data set. Species groups, isolates, species–drug pairs satisfying the inclusion rule, and labelled phenotype calls.",
    "table2": "Models compared and the feature levels they use (A, allele; H, hierarchy; K, class and subclass).",
    "table3": "Balanced accuracy by evaluation regime (mean over species–drug pairs; 95% species-clustered bootstrap interval). "
              "Bold marks the best model in each regime.",
    "table4": "Pre-specified confirmatory comparisons of the Proposed model against each comparator (Holm adjustment within the family of six; the Wilcoxon p-values behind it are anti-conservative because pairs of one species share isolates, so the bootstrap interval is the primary summary; "
              "HL, Hodges–Lehmann median paired difference in balanced accuracy with 95% species-clustered bootstrap interval; W/T/L, pairs in which Proposed "
              "was better, tied or worse).",
    "table5": "Ablation and negative control. Mean balanced accuracy over pairs (95% species-clustered interval) for each variant. The last two rows shuffle the hierarchy and class annotations among elements (negative control; exploratory).",
    "table6": "Recovery of withheld alleles by gene family under unseen-allele hold-out: share of resistant carriers predicted resistant (%). Families with at least five species–drug pairs, ordered by number of carrier draws; example withheld alleles are the most frequent in each family. Carrier draws are counted once per draw, so isolates can recur across draws and pairs. R1 recovers every carrier by construction.",
    "table7": "Deployment safeguards (exploratory; means over species–drug pairs). Panel A: balanced error of the calls retained after withholding the 10% of calls chosen by each rule (lower is better). "
              "Panel B: coverage of resistant isolates by class-conditional split-conformal sets, nominal 0.90; shift-simulating calibration applies the unseen-allele procedure inside the training fold, and the most recent 25% of the training fold applies to temporal hold-out only. "
              "Panel C: balanced accuracy when k labelled carriers of the withheld alleles are added to the training set (unseen-allele design only). Intervals and tests are in Supplementary Tables S18–S20.",
}
