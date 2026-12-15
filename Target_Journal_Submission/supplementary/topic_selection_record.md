# Topic selection, novelty map and hypotheses (Phases 1-5)

## Constraints applied
* Topic fixed by the user: antibiotic resistance.
* Journal: final acceptance <= 72 days, not MDPI, high-impact; see `journal_selection/` (mBio selected, with the Q1/APC/author-guideline items flagged as NOT VERIFIED).
* Hardware: CPU only (4 cores, 15 GB). Data must be public and downloadable through the sandbox proxy.
* No wet-lab or private clinical data. Everything must be re-derivable from public NCBI files.

## Chosen topic
**Robustness of genotype-to-phenotype antimicrobial-susceptibility prediction under realistic deployment shifts,
and a mechanism-hierarchy feature encoding with allele-masking that targets those shifts.**

Why this topic fits the constraints:
* NCBI Pathogen Detection supplies >30,000 isolates with AMRFinderPlus genotypes and laboratory S/I/R calls across eight species, free of licences.
* The question has an actionable microbiological content (which resistance mechanisms fail when a new allele appears, and why) that a
  microbiology journal such as mBio can use, rather than being a pure model-benchmarking exercise.
* The method is deliberately small (sparse logistic regression), so every ablation can be run on CPU with many seeds.

## Novelty stress test (abstract-level screening; PubMed, Crossref, OpenAlex, web search on 2026-12-15)
What is already published (so NOT claimed as novel):
1. Population-structure/lineage-aware evaluation and its bias (Yu et al. 2025; Luftinger et al. 2021; Hu et al. 2024; Hicks et al. 2019).
2. Rule-based vs ML comparison (Pesesky et al. 2016; Hu et al. 2024), including the observation that novel variants of known resistance
   factors confound rule-based calls while rare genes confound ML (Pesesky et al. 2016).
3. Gene/variant-level feature engineering for AMR ML (VAMPr, PARMAP, ResFinder/PointFinder features), multi-species training (Aytan-Aktug 2020).
4. Ontology-aware networks for ARG *function* annotation (ONN4ARG preprint) - different task.

What we did not find in our searches (stated cautiously; absence of evidence is not evidence of absence):
* a systematic held-out-allele evaluation for isolate-level phenotype prediction;
* a temporal hold-out comparison of genotype-based AST models on NCBI Pathogen Detection;
* training-time allele masking combined with curated mechanism-hierarchy features for this task.
Searches were abstract-level; full texts were not exhaustively screened. The manuscript will therefore use wording such as
"to our knowledge" and will list the closest prior studies.

## Risks that could sink the contribution (pre-registered handling)
| Risk | Handling |
|---|---|
| A transparent catalogue rule (R1) already performs as well as anything on unseen alleles | R1 is a pre-specified baseline; if it is equal/better the paper reports that honestly and reframes the contribution |
| Gains over LR-A are real but tiny | Equivalence (H3) and effect sizes with CIs are pre-registered; no claim beyond the CI |
| Temporal split is confounded with surveillance project | Disclosed; BIOPROJECT hold-out added as an exploratory contrast |
| Label noise / phenotype heterogeneity across laboratories | Label-noise robustness experiment; errors are analysed rather than hidden |
| Multiple comparisons | Confirmatory family limited to 6 tests, Holm-corrected; everything else labelled exploratory |
| Data snapshot drift | Provenance JSON and a compressed raw snapshot are committed |

## Hypotheses / research questions
See `code/experiments/PROTOCOL.md` (frozen before any full-run result). RQ1: do hierarchy features + allele masking improve generalisation to
unseen alleles? RQ2: to later time periods? RQ3: do they cost accuracy under ordinary random/cluster splits? RQ4: can unseen-element
flags triage the isolates most likely to be wrong? RQ5: how do they compare with a transparent catalogue rule and with stronger learners?

## Note on provenance of this record
The exploratory screening of alternative research directions that preceded this choice was done interactively and its complete candidate
table was not saved as a file; this record documents the selected topic, its novelty stress test and risks only.
