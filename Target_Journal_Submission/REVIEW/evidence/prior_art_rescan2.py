"""Review round 7 (second pass) (novelty skeptic): re-run PubMed searches for prior art on temporal / unseen-allele / hierarchy-feature evaluation of genotype-to-phenotype AMR models.
Prints the hits' titles for manual reading; writes prior_art_rescan2.json."""
import json, time, urllib.request, urllib.parse
Q = [
 '("CARD"[tiab] OR "Comprehensive Antibiotic Resistance Database"[tiab] OR "ARO"[tiab]) AND "machine learning"[tiab] AND (phenotype[tiab] AND predict*[tiab]) AND ("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("drug class"[tiab] OR "resistance class"[tiab] OR "gene family"[tiab]) AND (feature*[tiab] OR encoding[tiab] OR representation[tiab]) AND "machine learning"[tiab] AND genotype[tiab]',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("rare"[tiab] OR "low-frequency"[tiab] OR "unseen"[tiab] OR "novel"[tiab]) AND ("resistance genes"[tiab] OR "resistance determinants"[tiab] OR mutations[tiab]) AND "machine learning"[tiab] AND (generaliz*[tiab] OR robust*[tiab] OR "held-out"[tiab])',
 '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab]) AND ("genotype"[tiab]) AND ("temporal validation"[tiab] OR "temporal split"[tiab] OR "time-split"[tiab] OR "chronological"[tiab] OR "year-based"[tiab])',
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
json.dump(out, open("prior_art_rescan2.json", "w"), indent=1)
