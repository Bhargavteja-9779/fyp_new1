"""Review round 7 (novelty skeptic): re-run PubMed searches for prior art on temporal / unseen-allele / hierarchy-feature evaluation of genotype-to-phenotype AMR models.
Prints the hits' titles for manual reading; writes prior_art_rescan.json."""
import json, time, urllib.request, urllib.parse
Q = [
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND "machine learning"[tiab] AND (temporal[tiab] OR "time-based"[tiab] OR "later isolates"[tiab] OR prospective[tiab]) AND (genom*[tiab] OR "whole-genome"[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("novel alleles"[tiab] OR "unseen alleles"[tiab] OR "new alleles"[tiab] OR "novel variants"[tiab] OR "unseen variants"[tiab]) AND ("machine learning"[tiab] OR prediction[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("gene family"[tiab] OR hierarch*[tiab] OR ontology[tiab]) AND "machine learning"[tiab] AND (phenotype[tiab] AND predict*[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("out-of-distribution"[tiab] OR "distribution shift"[tiab] OR "dataset shift"[tiab] OR "covariate shift"[tiab]) AND (genom*[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("data leakage"[tiab] OR "population structure"[tiab] OR "phylogenetic"[tiab]) AND "machine learning"[tiab] AND (cross-validation[tiab] OR validation[tiab])',
 '"AMRFinderPlus"[tiab] AND "machine learning"[tiab] AND (phenotype[tiab] OR susceptibility[tiab])',
 '("antimicrobial resistance"[tiab]) AND ("leave-one-species-out"[tiab] OR "cross-species"[tiab] OR "transfer"[tiab]) AND "machine learning"[tiab] AND genotype[tiab]',
]
def get(url):
    for t in range(5):
        try:
            with urllib.request.urlopen(url, timeout=40) as r: return json.load(r)
        except Exception as e: time.sleep(2 * (t + 1))
    return None
out = []
for q in Q:
    s = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=25&sort=relevance&term=" + urllib.parse.quote(q))
    ids = s["esearchresult"]["idlist"] if s else []; cnt = s["esearchresult"].get("count") if s else None
    time.sleep(1.2)
    titles = []
    if ids:
        sm = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids))
        for i in ids:
            r = sm["result"].get(i, {}) if sm else {}
            titles.append(dict(pmid=i, year=r.get("pubdate", "")[:4], journal=r.get("source", ""), title=r.get("title", "")))
        time.sleep(1.2)
    out.append(dict(query=q, count=cnt, hits=titles))
    print("\n###", cnt, "|", q[:150])
    for t in titles[:25]: print(" ", t["pmid"], t["year"], t["journal"][:25], "|", t["title"][:150])
json.dump(out, open("prior_art_rescan.json", "w"), indent=1)
