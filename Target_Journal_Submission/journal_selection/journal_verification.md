# Journal verification log - what was checked, how, and what could not be verified

## Method for acceptance timelines (independent of publisher claims)
* `pubmed_timeline.py`: PubMed E-utilities; research articles (publication-type filters exclude reviews, editorials, comments, letters, news,
  erratum, retractions, case reports) published 2024-07-01..2025-12-15; <=400 most recent per journal; received->accepted days from
  `PubmedData/History`. 
* `crossref_timeline.py`: same window; Crossref `assertion` entries named `received` / `accepted` (used where PubMed lacks the dates:
  ASM, Taylor & Francis).
* Windowing on *publication* date (= acceptance window) avoids the right-censoring bias that windowing on received date would introduce.
* Outputs: `pubmed_dates_raw*.csv`, `pubmed_timeline_summary*.json`, `crossref_timeline_summary.json`, `journal_comparison.md`.
* Limitations: only articles whose record carries both dates; "most recent 400" is not a random sample; received->accepted includes revision
  time; journals can change policy; PubMed/Crossref dates are publisher-deposited. Several journals (Cambridge, Eurosurveillance, EID, Microbial Genomics,
  Frontiers via Crossref) have no usable dates -> **acceptance time unverifiable** for them.
* Publisher "first decision in N days" figures were *not* used as acceptance times. Examples showing why: Bioinformatics reports 23 d to first
  decision but its measured median to acceptance is 158 d; Briefings in Bioinformatics 8 d vs 119 d; Emerging Microbes & Infections 29 d vs 113 d.

## Impact factor / quartile evidence actually retrieved
| Journal | Value | Source | Reliability |
|---|---|---|---|
| mBio | JIF 5.4 (JCR 2024 data, 2025 release) | Wikipedia citing JCR | secondary; quartile not verified |
| Int J Infect Dis | JIF 4.3 (2024), Q1, 24/137 | ISID announcement image | society announcement citing JCR |
| J Antimicrob Chemother | JIF 4.1 (2025), 34/141 Infectious Diseases (Q1) | OUP journal page | publisher |
| Bioinformatics / Briefings in Bioinf. | 5.5 / 7.3 (2025) | OUP journal pages | publisher |
| Antimicrob Resist Infect Control | 4.4 (2024); median to acceptance 130 d | Springer journal page | publisher |

Clarivate JCR itself (jcr.clarivate.com) and the ASM, ScienceDirect and OUP pages returned HTTP 403 to automated access; no workaround was attempted.
No journal's quartile in the latest JCR could therefore be read first-hand.

## Not verified (explicit)
* mBio JCR quartile and category rank; latest (JCR 2026 release, JIF 2025) value.
* mBio APC, first-decision time, acceptance rate, current author-guideline limits, data/code policy.
* IJID author guidelines (ScienceDirect 403).
* Acceptance rates for any journal (none claimed).

## Integrity / legitimacy
mBio is published by ASM (founded 1899), indexed in MEDLINE/PubMed, Scopus and Science Citation Index Expanded (Wikipedia list). No predatory,
hijacked or suspicious journal was considered. No publication-integrity concern for mBio was searched beyond this; none is asserted either way.
