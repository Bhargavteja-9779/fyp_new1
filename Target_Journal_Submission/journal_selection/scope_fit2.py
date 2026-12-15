#!/usr/bin/env python3
"""Broader scope-fit query: any machine-learning / statistical-learning resistance-or-susceptibility prediction paper, 2021-2026."""
import json, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
EUT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
ML = '("machine learning"[tiab] OR "random forest"[tiab] OR "gradient boosting"[tiab] OR "XGBoost"[tiab] OR "deep learning"[tiab] OR "neural network"[tiab] OR "logistic regression"[tiab])'
RES = '(resistan*[tiab] OR "antimicrobial susceptibility"[tiab] OR "antibiotic susceptibility"[tiab])'
GEN = '(genom*[tiab] OR genotyp*[tiab] OR sequenc*[tiab] OR "AMR gene*"[tiab])'
DATES = '2021/01/01:2026/12/15[dp]'
def get(url, data=None):
    for i in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"User-Agent": "scope-fit/1.0"}), timeout=90).read()
        except Exception: time.sleep(2 * (i + 1))
    raise RuntimeError(url)
def run(ta, show):
    term = f'"{ta}"[ta] AND {ML} AND {RES} AND {GEN} AND {DATES} AND journal article[pt] NOT review[pt]'
    j = json.loads(get(EUT + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": term, "retmax": show or 1, "retmode": "json", "sort": "pub_date"})))
    cnt = int(j["esearchresult"]["count"]); ids = j["esearchresult"]["idlist"] if show else []
    tot = int(json.loads(get(EUT + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": f'"{ta}"[ta] AND {DATES} AND journal article[pt]', "retmax": 0, "retmode": "json"})))["esearchresult"]["count"])
    titles = []
    if ids:
        x = ET.fromstring(get(EUT + "efetch.fcgi", data=urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "xml"}).encode()))
        for a in x.iter("PubmedArticle"):
            titles.append((a.findtext(".//PMID"), a.findtext(".//Journal/JournalIssue/PubDate/Year") or "", "".join(a.find(".//ArticleTitle").itertext())))
    return dict(journal=ta, matches=cnt, total=tot, per1000=round(1000 * cnt / max(tot, 1), 2), titles=titles)
J = [("mBio", 15), ("Int J Infect Dis", 15), ("mSystems", 15), ("Clin Microbiol Infect", 0), ("J Antimicrob Chemother", 0), ("Int J Antimicrob Agents", 0),
     ("J Glob Antimicrob Resist", 0), ("J Clin Microbiol", 0), ("Microb Genom", 0), ("Microbiol Spectr", 0), ("Antimicrob Agents Chemother", 0),
     ("Infect Dis Ther", 0), ("Infection", 0), ("Front Microbiol", 0), ("Brief Bioinform", 0), ("Bioinformatics", 0), ("Comput Struct Biotechnol J", 0), ("Eur J Clin Microbiol Infect Dis", 0), ("J Infect", 0), ("Emerg Microbes Infect", 0)]
res = []
for ta, show in J:
    r = run(ta, show); res.append(r); print(f"{ta:32s} matches={r['matches']:4d} total={r['total']:6d} per1000={r['per1000']}", flush=True)
json.dump(res, open("scope_fit2_summary.json", "w"), indent=1)
for r in res:
    if r["titles"]:
        print("\n##", r["journal"])
        for pmid, y, t in r["titles"]: print("  ", y, pmid, t[:140])
