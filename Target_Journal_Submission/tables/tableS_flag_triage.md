**Table S. Unseen-element flag as a triage rule: workload (share flagged) vs share of errors captured**

| n | errors | flagged | errors_flagged | workload | capture | precision | lift | split | model | level |
|---|---|---|---|---|---|---|---|---|---|---|
| 97668 | 3915 | 10338 | 1139 | 0.1058 | 0.2909 | 0.1102 | 2.7486 | TEMPORAL | Proposed | pooled |
| 97668 | 4680 | 10338 | 1510 | 0.1058 | 0.3226 | 0.1461 | 3.0482 | TEMPORAL | LR-A | pooled |
| 97668 | 4542 | 10338 | 1499 | 0.1058 | 0.3300 | 0.1450 | 3.1180 | TEMPORAL | GBT-A | pooled |
| 581375 | 30931 | 160088 | 18734 | 0.2754 | 0.6057 | 0.1170 | 2.1996 | NOVEL | Proposed | pooled |
| 581375 | 67311 | 160088 | 54478 | 0.2754 | 0.8093 | 0.3403 | 2.9392 | NOVEL | LR-A | pooled |
| 581375 | 67834 | 160088 | 56210 | 0.2754 | 0.8286 | 0.3511 | 3.0093 | NOVEL | GBT-A | pooled |
