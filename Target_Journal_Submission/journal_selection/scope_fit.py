#!/usr/bin/env python3
"""Scope-fit evidence: number of recent PubMed papers per candidate journal that match computational / genomic AMR
prediction, plus the titles of the most recent matches (for manual inspection)."""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
EUT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOPIC = ('(("antimicrobial resistance"[tiab] OR "antibiotic resistance"[tiab] OR "antimicrobial susceptibility"[tiab]) AND '
         '("machine learning"[tiab] OR "deep learning"[tiab] OR "genotype-phenotype"[tiab] OR "genotype to phenotype"[tiab] OR '
         '"predict*"[tiab] AND "whole-genome sequenc*"[tiab]))')
DATES = '2023/01/01:2026/12/15[dp]'
def get(url, data=None):
    for i in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"User-Agent": "scope-fit/1.0"}), timeout=90).read()
        except Exception: time.sleep(2 * (i + 1))
    raise RuntimeError(url)
def run(ta, nshow):
    term = f'"{ta}"[ta] AND {TOPIC} AND {DATES}'
    j = json.loads(get(EUT + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": term, "retmax": nshow, "retmode": "json", "sort": "pub_date"})))
    ids, cnt = j["esearchresult"]["idlist"], int(j["esearchresult"]["count"])
    allq = json.loads(get(EUT + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": f'"{ta}"[ta] AND {DATES} AND journal article[pt]', "retmax": 0, "retmode": "json"})))
    tot = int(allq["esearchresult"]["count"])
    titles = []
    if ids:
        x = ET.fromstring(get(EUT + "efetch.fcgi", data=urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "xml"}).encode()))
        for a in x.iter("PubmedArticle"):
            titles.append((a.findtext(".//PMID"), "".join(a.find(".//ArticleTitle").itertext())))
    return dict(journal=ta, matches=cnt, total_articles=tot, share_per_1000=round(1000 * cnt / max(tot, 1), 2), titles=titles)
if __name__ == "__main__":
    J = ["mBio", "Int J Infect Dis", "J Antimicrob Chemother", "Clin Microbiol Infect", "Int J Antimicrob Agents", "J Glob Antimicrob Resist",
         "Bioinformatics", "Brief Bioinform", "NAR Genom Bioinform", "Microbiol Spectr", "mSystems", "J Clin Microbiol", "Antimicrob Agents Chemother",
         "Microb Genom", "Comput Struct Biotechnol J", "Infect Dis Ther", "Infection", "Front Microbiol", "Eur J Clin Microbiol Infect Dis",
         "J Hosp Infect", "Commun Med", "Genome Med", "EBioMedicine", "Emerg Microbes Infect", "Sci Rep"]
    res = []
    for ta in J:
        r = run(ta, 12 if ta in ("mBio", "Int J Infect Dis", "Infection", "mSystems", "Microb Genom") else 0); res.append(r)
        print(f"{ta:34s} matches={r['matches']:4d}  total={r['total_articles']:6d}  per1000={r['share_per_1000']}", flush=True)
    json.dump(res, open("scope_fit_summary.json", "w"), indent=1)
    for r in res:
        if r["titles"]:
            print("\n##", r["journal"])
            for pmid, t in r["titles"]: print("  ", pmid, t[:150])
