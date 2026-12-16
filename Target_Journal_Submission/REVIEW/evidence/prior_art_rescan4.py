"""Novelty-extension scan, second source (D7): OpenAlex (journal articles and preprints, title/abstract/full-text-indexed search) and arXiv, for conformal prediction, abstention and
adaptation in genome-based antimicrobial-resistance prediction under shift.  Prints the hits' titles for manual reading; writes prior_art_rescan4.json.  Topic queries only; nothing else is sent."""
import json, time, urllib.request, urllib.parse
Q = [
 "conformal prediction antimicrobial resistance genome",
 "conformal prediction antibiotic susceptibility whole genome sequencing",
 "selective prediction abstention antimicrobial resistance genotype phenotype",
 "uncertainty quantification genotype to phenotype antimicrobial resistance prediction distribution shift",
 "novel resistance alleles unseen in training machine learning antimicrobial susceptibility prediction",
 "temporal drift genomic antimicrobial resistance prediction models calibration",
]
def get(url):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-scan"}), timeout=40) as r: return r.read().decode()
        except Exception as e: err = str(e); time.sleep(2 * (t + 1))
    return None
out = []
for q in Q:
    res = {"query": q, "openalex": [], "arxiv": []}
    t = get("https://api.openalex.org/works?per-page=15&select=doi,title,publication_year,type,primary_location&search=" + urllib.parse.quote(q))
    if t:
        for w in json.loads(t).get("results", []):
            loc = (w.get("primary_location") or {}).get("source") or {}
            res["openalex"].append(dict(year=w.get("publication_year"), type=w.get("type"), venue=loc.get("display_name"), title=w.get("title"), doi=w.get("doi")))
    a = get("http://export.arxiv.org/api/query?max_results=10&search_query=all:" + urllib.parse.quote(q))
    if a:
        import re
        for e in re.findall(r"<entry>(.*?)</entry>", a, re.S):
            ti = re.search(r"<title>(.*?)</title>", e, re.S); yr = re.search(r"<published>(\d{4})", e)
            res["arxiv"].append(dict(year=yr.group(1) if yr else None, title=" ".join(ti.group(1).split()) if ti else None))
    out.append(res); time.sleep(1)
    print("\n###", q)
    for w in res["openalex"]: print("  OA", w["year"], (w["venue"] or "")[:28], "|", (w["title"] or "")[:140])
    for w in res["arxiv"]: print("  arXiv", w["year"], "|", (w["title"] or "")[:140])
json.dump(out, open("prior_art_rescan4.json", "w"), indent=1)
