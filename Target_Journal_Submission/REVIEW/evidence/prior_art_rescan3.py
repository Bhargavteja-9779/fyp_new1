"""Novelty-extension scan (D7): PubMed prior art for (i) abstention / reject option / selective prediction, (ii) conformal prediction, (iii) calibration or uncertainty under shift,
(iv) learning curves after a new resistance allele appears, in genotype-to-phenotype antimicrobial resistance prediction.  Prints the hits' titles for manual reading; writes prior_art_rescan3.json."""
import json, time, urllib.request, urllib.parse
AMR = '("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab] OR "antimicrobial susceptibility"[tiab] OR "AMR"[tiab])'
GEN = '(genom*[tiab] OR genotype*[tiab] OR "whole-genome"[tiab] OR "resistance genes"[tiab] OR "k-mer"[tiab])'
Q = [
 f'{AMR} AND {GEN} AND ("conformal prediction"[tiab] OR "conformal"[tiab])',
 f'{AMR} AND {GEN} AND ("selective prediction"[tiab] OR "reject option"[tiab] OR "abstention"[tiab] OR "abstain"[tiab] OR "rejection"[tiab] OR "deferral"[tiab])',
 f'{AMR} AND {GEN} AND (predict*[tiab]) AND ("uncertainty"[tiab] OR "calibration"[tiab] OR "calibrated"[tiab] OR "out-of-distribution"[tiab] OR "confidence"[tiab]) AND ("machine learning"[tiab] OR "deep learning"[tiab])',
 f'{AMR} AND {GEN} AND ("novel allele"[tiab] OR "novel alleles"[tiab] OR "new allele"[tiab] OR "previously unseen"[tiab] OR "unseen"[tiab] OR "novel variant"[tiab]) AND (predict*[tiab] OR classif*[tiab])',
 f'{AMR} AND ("learning curve"[tiab] OR "sample size"[tiab] OR "few-shot"[tiab] OR "active learning"[tiab] OR "continual learning"[tiab] OR "online learning"[tiab] OR "retrain*"[tiab]) AND {GEN} AND (predict*[tiab])',
 '("conformal prediction"[tiab]) AND (bacteria*[tiab] OR "antibiotic"[tiab] OR "antimicrobial"[tiab] OR "pathogen"[tiab])',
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
json.dump(out, open("prior_art_rescan3.json", "w"), indent=1)
