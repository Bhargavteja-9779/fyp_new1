# Experimental protocol (frozen before any model was trained or evaluated)

Status: written 2026-12-15, *before* running `src/evaluation/run_experiments.py`. Any later change is
recorded in `experiments/DEVIATIONS.md` with the reason and whether results had been seen.

## 1. Question

Genotype-to-phenotype antimicrobial-susceptibility (AST) predictors are usually evaluated with random
cross-validation. In deployment they meet (i) isolates sampled later in time, from other surveillance
programmes, (ii) isolates from lineages absent from training and (iii) resistance-gene *alleles* that were
never seen in the training data (new alleles are added to AMRFinderPlus every release).

We ask whether a *mechanism-hierarchy* representation of detected AMR elements, combined with
*allele-masking* augmentation during training, makes genotype-based AST models more robust to unseen
alleles and to temporal shift than the usual allele-level representation, without losing accuracy
in-distribution.

## 2. Hypotheses (directional, stated in advance)

| ID | Hypothesis | Primary test |
|----|-----------|--------------|
| H1 | Under the controlled novel-allele hold-out, Proposed (multi-resolution features + allele masking, logistic regression) has higher balanced accuracy than the same logistic regression on allele-level features (LR-A). | Wilcoxon signed-rank over species-drug pairs, paired by pair |
| H2 | Under the temporal split, Proposed has higher balanced accuracy than LR-A. | same |
| H3 | Under random and SNP-cluster-disjoint splits, Proposed is *not worse* than LR-A by more than 0.02 balanced accuracy (equivalence margin). | TOST on paired pair-level differences |
| H4 | In the temporal split, isolates carrying >=1 AMR element never seen in training ("novelty flag") have a higher error rate than unflagged isolates. | Cochran-Mantel-Haenszel over pairs |
| H5 | Proposed matches or exceeds the a-priori catalog rule R1 and the best allele-level learner under temporal shift (descriptive, with CIs; no claim of superiority without a significant paired test). | as H1 |

Confirmatory family: H1, H2 (each against LR-A, LightGBM-A, R1 => 6 comparisons, Holm-corrected).
Everything else (ablations, robustness, species transfer, bioproject shift, efficiency, error analysis) is
exploratory and reported as such.

## 3. Data

* Source: NCBI Pathogen Detection `latest_snps/AMR/*.amr.metadata.tsv` (snapshot retrieved 2026-12-15) for
  *E. coli/Shigella*, *Salmonella*, *Klebsiella*, *Campylobacter*, *S. aureus*, *P. aeruginosa*,
  *Acinetobacter*, *N. gonorrhoeae*. AMR genotype = AMRFinderPlus element list in `AMR_genotypes`.
  Phenotype = `AST_phenotypes` (lab-reported S/I/R). Catalog = AMRFinderPlus database 2026-10-29.1.
* Labels: R=1, S=0. I / SDD / DD / NS / ND excluded from the primary analysis. Conflicting repeated calls dropped.
* Inclusion of a species-drug pair: >=400 labelled isolates and >=50 isolates in the minority class.
  (Rule fixed before looking at any model output; 108 pairs satisfied it.)
* Deduplication: one record per `asm_acc` and per `biosample_acc`.
* Leakage groups: Pathogen Detection SNP cluster (PDS). Unclustered isolates are singleton groups.

## 4. Splits (all deterministic given the seed list in `config/default.yaml`)

| Name | Construction |
|------|--------------|
| RAND | 5-fold stratified (by label) CV, 1 repeat (seed 0). |
| GROUP | 5-fold StratifiedGroupKFold on SNP-cluster groups, 2 repeats (seeds 0,1). No cluster appears in both train and test. |
| TEMPORAL | Cutoff year Y* = year whose cumulative isolate share is closest to 0.70 (ties -> earlier); train = collection year <= Y*, test = year > Y*. Isolates without a year are excluded from this split only. Requires >=30 test isolates with >=10 in the minority class. NB: time is confounded with surveillance project; this is reported openly (see BIOPROJECT). |
| NOVEL | Controlled unseen-allele hold-out. Candidate alleles = elements whose catalog subclass tokens intersect the drug's R1 token set, carried by 5 .. 10% of the pair's labelled isolates. 30% of candidates (>=2) are held out (seeds 0-7); **all** isolates carrying a held-out allele go to test together with a random 20% of the remaining isolates (stratified); train contains no held-out allele. Draws with <10 minority isolates in test are skipped. Primary metric on the full test set; carrier-subset sensitivity (1-VME) is reported separately. |
| BIOPROJECT (exploratory) | Leave-one-bioproject-out for bioprojects holding >=10% of a species' labelled isolates. |
| LOSO (exploratory) | Leave-one-species-out for drugs with qualifying pairs in >=3 species; train on pooled other species with species indicator removed. |

Vocabulary, feature scaling and any selection are fit on the training fold only. Elements absent from
the training fold are dropped at test time (this is the realistic deployment behaviour for alleles
unseen by a deployed model).

## 5. Methods compared

| Code | Method | Features | Notes |
|------|--------|----------|-------|
| R1 | AMRFinderPlus catalog rule | core-scope elements | a-priori mapping in `config/drug_rules.yaml`; no training |
| R2 | Data-calibrated catalog rule | subclass/class tokens | token kept if train PPV>=0.5 and support>=5; R if any kept token present |
| LR-A | Logistic regression (L2, C=1, balanced) | allele-level (A) | the common baseline |
| RF-A | Random forest (200 trees, balanced_subsample) | A | |
| GBT-A | LightGBM (200 trees, 15 leaves, lr 0.05, balanced) | A | gradient-boosted trees; state of practice for this task |
| MLP-A | 1x64 MLP, dropout 0.2, wd 1e-4, 40 epochs (PyTorch; CUDA/MPS/CPU auto) | A | |
| LR-H | LR | H+K only (no allele) | coarse mechanism-level model |
| GBT-MR | LightGBM | A+H+K | tests whether the representation is model-agnostic |
| **Proposed** | LR (C=1, balanced) + allele-masking augmentation | A+H+K | training set replicated K=5 times (1 clean + 4 masked), each allele-level entry zeroed w.p. p=0.3, sample weights 1/K so the effective regularisation equals that of LR-A |

No hyper-parameter was tuned on test data. All defaults above are fixed; sensitivity to C and p is an
exploratory analysis. Decision threshold 0.5 on predicted probability for every probabilistic model.

## 6. Metrics

Primary: balanced accuracy (R positive). Secondary: MCC, macro-F1, AUROC, AUPRC, very-major-error rate
(VME = R predicted S / all R), major-error rate (ME = S predicted R / all S), Brier score, expected
calibration error (10 bins). Unit of analysis for inference: species-drug pair (mean over its folds/draws).

## 7. Statistics

* Paired comparisons across pairs: Wilcoxon signed-rank (two-sided), matched-pairs rank-biserial
  correlation as effect size, Hodges-Lehmann median difference with a species-clustered bootstrap
  95% CI (10,000 resamples of species, then pairs within species); Holm correction within the confirmatory family.
* Because pairs of one species share isolates, a sensitivity analysis keeps one pair per (species, drug class).
* Per-isolate paired comparisons for single pairs: McNemar exact test on pooled out-of-fold predictions.
* Equivalence (H3): two one-sided tests, margin +-0.02 balanced accuracy.
* H4: Cochran-Mantel-Haenszel across pairs.
* No claim of significance is made unless the pre-specified test supports it.

## 8. Ablation (exploratory but pre-listed)

Feature sets: A, A+H, A+K, A+H+K, H+K, H; masking p in {0, 0.1, 0.3, 0.5, 0.7}; replicates K in {1, 5}.

## 9. Robustness / generalisation / efficiency (exploratory)

Label noise (5%, 10% random flips of training labels); element dropout at test time (10%, 30% of detected
elements removed, simulating missed detections); training-set size (10, 25, 50, 100%); minority-class
down-sampling; BIOPROJECT and LOSO shifts; training/inference time, parameters, peak memory.

## 10. Seeds and compute

Seeds fixed in config: [0, 1, 2] for stochastic learners, split seeds as above. CPU-only run (4 cores).

## 11. Disclosure

Pipeline debugging used `--mode quick` (sub-sampled species and drugs); no result of the full run
was inspected before this document was committed.
