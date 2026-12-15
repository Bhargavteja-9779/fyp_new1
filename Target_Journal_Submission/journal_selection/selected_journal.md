# Selected target journal

```
TARGET JOURNAL:            mBio
PUBLISHER:                 American Society for Microbiology (ASM), in association with the American Academy of Microbiology
ISSN:                      2150-7511 (online)                       [Wikipedia infobox; not re-checked at ASM (HTTP 403)]
JCR STATUS:                Indexed in Science Citation Index Expanded (Web of Science)   [Wikipedia citing a Clarivate list; secondary source]
JCR QUARTILE:              NOT VERIFIED. Journal Impact Factor 5.4 in the Microbiology category makes Q1 very likely, but the
                           JCR category rank could not be read (Clarivate and ASM pages refuse automated access).
JOURNAL IMPACT FACTOR:     5.4 (2025 JCR release, i.e. citation year 2024) - Wikipedia citing JCR. Aggregators report 5.1-5.4.
JCR SUBJECT CATEGORY:      Microbiology (expected; NOT verified)
VERIFIED REVIEW/DECISION   NOT VERIFIED (ASM metrics page returned HTTP 403). No first-decision figure is used anywhere in this
TIMELINE:                  package.
VERIFIED ACCEPTANCE        Independently computed (not publisher-claimed): median 45 days from *received* to *accepted*
TIMELINE:                  (IQR 25-82 d; 71.2% of papers accepted within 72 days; n = 354 research articles published
                           2024-07-01..2025-12-15 with both dates in Crossref publication-history assertions).
                           This is a distribution, not a guarantee: ~29% of papers took longer than 72 days.
APC:                       NOT VERIFIED (open access, CC-BY per Wikipedia; fee schedule not retrievable).
SCOPE FIT:                 Broad-scope microbiology journal; has published computational/genomic AMR work (see below).
RESEARCH FIT:              Moderate. Genotype-to-phenotype AST prediction + deployment-shift evaluation is a genomic-AMR methods
                           study; fit depends on foregrounding the microbiological content (which resistance mechanisms
                           fail under shift and why), not the ML alone.
KEY AUTHOR GUIDELINES:     NOT RETRIEVED (HTTP 403). Manuscript follows ASM's long-standing article layout (Abstract, Importance,
                           Introduction, Results, Discussion, Materials and Methods, Data availability, References).
                           Word/figure limits, Importance-statement limit and data/code rules MUST be re-checked at submission.
KEY REJECTION RISKS:       (1) scope: reviewers may judge a benchmarking/method paper as insufficiently "microbiology";
                           (2) novelty: lineage-aware AMR evaluation is already published (Yu 2025; Hu 2024; Lueftinger 2021);
                           (3) moderate dataset sizes for some pairs; (4) NCBI-curated AST heterogeneity; (5) no new wet-lab data.
```

## Why mBio (and why not the alternatives)

User constraint: final acceptance must not exceed 72 days; reputable publisher; not MDPI; topic = antibiotic resistance.
Among 80+ journals measured, only five had a verified *median* received-to-accepted time <= 72 days:

| Journal | Median (d) | %<=72d | Verdict |
|---|---|---|---|
| mBio (ASM) | 45 | 71.2 | **selected** - fast, Q1-level IF, published comparable genomic AMR studies |
| Infectious Diseases and Therapy (Springer) | 57 | 64.3 | rejected - clinical-therapy scope; 0-1 comparable papers |
| Frontiers in Microbiology | 63 | 57.8 | rejected - mega-journal, not verified Q1, weaker reputation fit |
| Int J Infect Dis (Elsevier/ISID) | 66 | 58.4 | rejected - JCR Q1 (JIF 4.3, 24/137) but almost no computational/genomic AMR-prediction papers (scope mismatch) |
| Lancet Regional Health - Europe | 73 | 49.9 | rejected - 73 d median (> limit), regional-health scope |

Best *scope* fit was mSystems (ASM; computational/ML microbiology; 12 matching papers/1000) but its verified median is 79 days (> 72), and
Oxford journals (Bioinformatics 158 d, Briefings in Bioinformatics 119 d, JAC 119 d, NAR Genomics & Bioinformatics 152 d,
GigaScience 177 d) are far above the limit despite short *first-decision* times (8-23 days), which are a different quantity.
Per the brief, a fast journal with poor fit (IJID, IDT, Frontiers) and a well-fitting journal over the time limit (mSystems) were both rejected.

## Fallback if mBio declines

mSystems (ASM): best scope fit, median 79 d (exceeds the 72-day preference by 7 days) - transfer is plausible within ASM. Not pre-negotiated; this is an observation, not a promise.
