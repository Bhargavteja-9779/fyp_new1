# Review 07 — Reviewer #7: scientific writing, structure, unsupported claims, terminology, mathematics, figures, tables, references, journal-guideline compliance (round 7)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). Numbers are filled from the result files of run 2.

**Reviewer stance.** A copy-editing scientist and statistician. Reads every sentence for a claim, asks "which table supports this?", checks that each symbol is defined once and used the same way, and looks up three references at random.

**Material reviewed.** The rebuilt DOCX (`Final_Manuscript.docx`), the supplement, `claim_evidence_map.csv`, `REVIEW/evidence/consistency_audit.py`, `citation_audit.py`, `qualitative_claims_check.py`.

**Verdict: MINOR REVISION.** Writing was found to be sound in structure but had terminology drift, three ambiguous phrases and four mis-attached citations. All fixed.

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | MAJOR | **Four citations attached to claims their abstracts do not support**: Ellington 2017 was cited as evidence that genotype and phenotype agree well (its abstract says the evidence is "either poor or non-existent" and must expand); Feldgarden 2021 for "new alleles are added with every release" (not stated); a bundle of Yu 2025, Hicks 2019 and Lüftinger 2021 for one claim; Pesesky 2016 paraphrased loosely | FIXED — each claim re-attached to the reference that states it, wording aligned with the abstract (details in the citation audit below) |
| 2 | MODERATE | **Terminology drift.** The third feature level was called "attribute" in the Methods and Table 5 and "class" elsewhere; the novelty flag was called "novel" (a microbiologist reads "newly discovered gene"); "NOVEL" is also the name of the split | FIXED — "class level (K)" throughout; "unseen-element flag"; "NOVEL" is defined once as the controlled unseen-allele hold-out and appears only as a split label in captions |
| 3 | MODERATE | **Ambiguous "major errors"** in the abstract can be read as "serious mistakes" by non-specialists; the term is also a defined quantity (ME) | FIXED — the abstract says "false resistance calls (major errors)" |
| 4 | MODERATE | **"p = <0.0001"** (ungrammatical) and "a 11.0%" | FIXED in the template layer ("p <0.0001"; sentence recast) |
| 5 | MODERATE | **The model was described in words only**; a reviewer cannot check the claim that masking leaves the regularisation strength unchanged | FIXED — Eq. 1–3 added and checked against scikit-learn's objective (½‖w‖² + C Σ sample-weight × class-weight × loss; the 1/K sample weight makes the K copies weigh as much as the original; the balanced class weights computed on the replicated label vector are identical to those of the original) |
| 6 | MODERATE | **Per-species claims**: "gain largest for X, smallest for Y" ignored that two species rest on one or two pairs | FIXED — restricted to species with at least five pairs, the others named with their pair counts |
| 7 | MINOR | "most unseen elements belonged to a family already present in training" (54% under temporal hold-out is a bare majority) | FIXED — "more than half", with both percentages |
| 8 | MINOR | A claim that the gain is "zero for N. gonorrhoeae" (it is +0.002, one pair) | FIXED — claim now generated from data and guarded by an assertion that fails the build if the species ordering changes |
| 9 | MINOR | Inflated wording | Audited: no occurrence of "revolutionary", "perfect", "guaranteed", "unprecedented", "100% accurate", "solves", "state-of-the-art" (`consistency_audit.py`); "robust" used for the unseen-allele and temporal claims only where the sensitivity analyses support it |

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Placeholders, NaN, TODO in the built DOCX | none (three author-completion placeholders remain by design: authors, funding/competing interests, repository DOI) | `evidence/consistency_audit.py` |
| Abstract and Importance word limits (assumed 250 and 150) | pass | same |
| Every table and figure cited has a caption and appears in numerical order; every supplementary item cited exists | pass | same |
| Reference numbering 1..n, in order of first citation | pass | same |
| Every templated number has a source file and field | pass | same, `claim_evidence_map.csv` |
| Qualitative sentences tested against result files | 39/39 | `evidence/qualitative_claims_check.py` |
| Methods constants versus code and configuration | 37/37 | `evidence/code_vs_manuscript.py` |
| **Citation audit.** Crossref re-queried for each DOI; title, first-author family name, year and journal compared with the stored record | 37/37 match (transient failures retried with back-off) | `evidence/citation_audit.py`, `.json` |
| **Do references support the sentences?** PubMed abstracts retrieved for 28 of 37 DOI references and read against the sentence in which each is cited | four mis-attachments found and fixed (issue 1); the nine without abstract are classical statistics papers and an ecology paper, which support method statements only and were not read against the text | `evidence/abstracts_pubmed_full.json` |
| Visual check of the rendered PDF (page images) | layout, tables and equations render; tables are set at a legible size | see `final_audit.md` |

## Author response and changes
All fixes above are in the submitted files. The reference list is generated from Crossref/OpenAlex records (`supplementary/citations/build_refs.py`), not typed by hand; the only overrides (Mantel & Haenszel authors, page ranges, the label of a bioRxiv preprint) are marked in the script.

## Unresolved
* **Full texts were not read**; "supports the sentence" means "is consistent with the abstract". Nine references were not read against the text.
* **Journal formatting is assumed.** The target journal's current author instructions (word limits, Importance statement length, reference style, section order, figure specifications) could not be retrieved (HTTP 403). Abstract ≤250 words, Importance ≤150 words, numbered references in order of first citation, Results–Discussion–Materials and Methods order follow the publisher's usual convention and must be checked by the corresponding author before submission.
* English is the author-agent's; a native-speaker edit has not been done.
