# Review 09 — Reviewer #9: Associate Editor of the target journal (round 9)

> Internal, self-conducted adversarial review (see `review_01` for the provenance note). It is a *simulation* of an editorial triage written by the author-agent from the journal's publicly visible profile; it is not the opinion of any editor, and the journal's own guidelines could not be retrieved (HTTP 403), so every statement about what the journal "requires" is an assumption.

**Reviewer stance.** An Associate Editor at a broad-scope, open-access microbiology journal who handles manuscripts that mix computation and microbiology. Asks, in this order: (1) is it in scope, (2) does it say something a microbiologist will use, (3) is it technically sound enough to send to two reviewers, (4) would it survive them, (5) is the package complete.

**Material reviewed.** Manuscript, Importance statement, cover letter draft, supplement, code package, `journal_selection/*`.

**Decision as editor: SEND FOR EXTERNAL REVIEW — expect major revision; real desk-rejection risk on scope.** This is a judgement, not a probability and not a prediction of acceptance.

## Classified issues

| # | Class | Issue | Status |
|---|---|---|---|
| 1 | MAJOR (desk-rejection risk) | **Scope.** The paper is a benchmark of evaluation designs plus an encoding. Journals of this kind prefer new biology | OPEN, mitigated. The journal has published comparable computational work on resistance prediction (e.g. reference 27 on confidence-based prediction of resistance, and a broader record of genomic AMR studies recorded in `journal_selection/journal_comparison.md`); the manuscript foregrounds *which resistance determinants are rescued* (Table 6: blaCMY, blaCTX-M, gyrA, dfrA) and *where the catalogue rule fails* (Table S14), and has an Importance statement for a general readership. A better-fitting alternative (an ASM computational-biology journal) exists but its measured median time to acceptance (79 days) exceeds the 72-day limit set for this project |
| 2 | MAJOR | **Significance.** The unseen-allele gain ({{conf_NOVEL_LR-A_hlci}}) is for catalogue-matched alleles; the temporal gain ({{conf_TEMPORAL_LR-A_hlci}}) is small | REPORTED honestly: abstract and Discussion say "small" and "upper-range"; the strongest practical result is the unseen-element flag ({{h4_Proposed_errflag}}% vs {{h4_Proposed_errunfl}}% error), which is also modest in coverage ({{triage_TEMPORAL_Proposed_capture}}% of errors captured) |
| 3 | MAJOR | **No wet-laboratory, no independent cohort.** Reviewers at this kind of journal often ask for prospective or external validation | OPEN. The paper is explicit that it is a retrospective analysis of public surveillance data; the nearest approximation is the bioproject hold-out (exploratory) |
| 4 | MODERATE | **Reproducibility statement.** Data/code availability needs a persistent identifier | OPEN, requires the authors: a public repository with DOI and licence must be created; placeholders are marked in the manuscript and cover letter |
| 5 | MODERATE | **Compliance items.** Author list, affiliations, contributions, funding, competing interests, ethics statement, AI-assistance disclosure | OPEN, requires the authors; the cover letter and manuscript carry marked placeholders. Ethics: public, de-identified surveillance metadata only |
| 6 | MODERATE | **Reviewers will ask for a comparison with published tools** | OPEN (see review 08). A short rebuttal paragraph can say the study isolates the *encoding*, but a reviewer may still demand the comparison |
| 7 | MINOR | Length and structure | Abstract {{abstract_words}} words; Importance {{importance_words}} words; assumed limits 250 and 150 (unverified) |
| 8 | MINOR | The paper introduces many sub-analyses | Core story is in four Results subsections; the rest is in the supplement. An editor may still ask to cut |

## Would it survive peer review?
* **Likely reviewer questions** (in order): scope and biological novelty; why the temporal improvement is small and whether it is real (answered with the one-pair-per-class, mixed-model, jackknife and tuned-baseline analyses); whether unseen alleles are realistic (answered by the whole-family hold-out, with limits); comparison with published tools (not answered); data heterogeneity (disclosed).
* **Where the paper is strong:** pre-specified confirmatory family with six Holm-adjusted tests, a negative control that removes the gain, a documented reproducibility failure and its repair, a deviations log, and honest reporting of small or non-robust effects.
* **Where it is exposed:** it can be read as an incremental feature-engineering paper evaluated on one catalogue; no external data; moderate biological insight.

## Checks performed (evidence)
| Check | Result | File |
|---|---|---|
| Journal profile, comparable papers, time to acceptance | median received-to-accepted 45 days (n = 354 research articles, 71.2% within 72 days; distribution, **not a guarantee**) computed from Crossref publication-history dates; first-decision time, quartile, current impact factor, APC and author guidelines **not verified** | `journal_selection/journal_verification.md` |
| Package completeness against the brief | manuscript DOCX/PDF, cover letter, code with README, results, figures, tables, supplement, ten reviews, final audit, rejection-risk report, manifest | `supplementary/MANIFEST.md` |
| Declarations | ethics statement present; funding, competing interests, author contributions, AI-assistance disclosure are placeholders for the authors | manuscript, cover letter |

## Author response and changes
Added the cover-letter statements on related work and on what the paper does *not* claim; left every declaration as an explicit placeholder rather than inventing it.

## Unresolved
* The journal's author guidelines, scope text, current impact factor and quartile, APC, and typical first-decision time were not verified. The 72-day target was checked against a historical distribution only; actual time depends on reviewers, revisions and author turnaround.
* Whether the editor considers the paper in scope cannot be determined from here.
