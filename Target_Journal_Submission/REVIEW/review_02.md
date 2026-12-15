# Review 02 — Reviewer #2: novelty, prior art, contribution differentiation

> **Provenance.** Internal, self-conducted adversarial review written by the author-agent from a mandated viewpoint (project brief, review round 2). It is not an independent peer review and must not be presented as one. Every item under "Checks performed" names an evidence file that can be re-run.

**Reviewer stance (round 2: different from Reviewer #1).** Focus on novelty, prior art, differentiation, whether the work is incremental and whether the claimed gap is genuine. Sets out to find prior art in three places: (a) structure- or time-aware validation of resistance
predictors, (b) hierarchical or functional feature encodings, (c) failure on novel variants of known resistance genes.

**Material reviewed.** Introduction, Discussion, claim–evidence map; the literature file of the project (`supplementary/citations/`); results of two additional PubMed passes.

**Verdict: ACCEPTABLE ONLY IN A NARROWED FORM.** The paper must not claim a new method or "the first" study. What survives the search is an *evaluation* claim: loss in accuracy under controlled unseen-allele and temporal
hold-outs, measured across many species and drugs, with a test of whether the encoding of detected elements changes that loss. The manuscript was already worded this way; this review checked that it remains true.

## Issues (classified)

**FATAL:** none found. **MAJOR:** 1–4 below. **MODERATE:** search coverage (see Unresolved). **MINOR:** wording of the novelty statement.

## Major concerns
1. **The hierarchy feature is a gene-family one-hot.** Gene-family, ortholog and pan-genome features exist (Her 2018, Kim 2020 VAMPr, Li 2020 PARMAP). *Response:* agreed, the Introduction says so; the paper's
   claim is not the invention of such features but that they are what protects against unseen alleles, tested by ablation and by a negative control (shuffled annotations remove the gain).
2. **Masking is dropout on inputs.** *Response:* agreed, and the data say it is not essential (LR-H without any allele feature performs as well under shift; masking adds a small increment). The paper states this in the abstract and Discussion.
3. **The failure mode is known.** Pesesky 2016 (rules fail on novel variants, ML on rare genes) and Kim 2022 (ML treats genes as independent and may fail on new variants of known genes) describe it qualitatively.
   *Response:* both are now cited with exactly what their abstracts say (Introduction paragraph 2); the claim is the quantification.
4. **Time- and structure-aware evaluation exists.** Yu 2025, Hu 2024, Lüftinger 2021, Hicks 2019, Nguyen 2019 (stable over time, one species). *Response:* cited; not claimed.

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Seven PubMed queries (temporal, unseen/novel alleles, hierarchy, distribution shift, leakage/structure, AMRFinderPlus + ML, cross-species) | Nothing contradicts the narrowed claim. Three newly found, relevant studies were added to the Introduction: Zheng 2026 (KEGG-orthology features vs presence/absence, *A. baumannii*, independent cohort), Ghosh 2025 (bioRxiv preprint; multiscale features by time and location), Sardar 2026 (review calling for temporal and external validation) | `evidence/prior_art_rescan.py`, `.json`, `prior_art_new_abstracts.json` |
| Second pass, four more queries (CARD/ARO + ML, drug-class/gene-family features, rare/unseen genes + generalisation, temporal-split wording) | 0–12 hits each; none is a study of unseen-allele hold-out or of hierarchy-encoded catalogue features across species. Closest: a deep-transfer-learning paper on *novel antibiotics* (a different problem) and a 2026 discordance-analysis paper on species- and drug-class-specific mechanisms | `evidence/prior_art_rescan2.py`, `.json` |
| Abstract-level reading | Abstracts of the cited content references were retrieved from PubMed and read (`evidence/abstracts_pubmed_full.json`); Roberts 2017 (ecology cross-validation) is not indexed there and was confirmed only by its Crossref record | see review 09 |

## Author response and changes
* Introduction paragraph 2 now carries the qualitative prior art (Pesesky, Kim) *before* stating what was not found; paragraph 3 (new) places Zheng, Ghosh and Sardar.
* The statement of novelty is hedged to "in the literature we reviewed" and says that only abstracts were read.
* Cover letter has a Related-work paragraph that says the same.

## Unresolved
* **Search coverage is limited to PubMed title/abstract queries** (plus Crossref and OpenAlex for verification). Google Scholar, Web of Science, bioRxiv/arXiv full text and the grey literature were not searched.
  Prior art may exist that these searches missed; a reader who knows of it will be right to say so.
* For several references only abstracts, not full texts, were read.
* A reader could still judge the contribution incremental. The defence is the evidence for the mechanism (negative control, family recall), not novelty of technique.
