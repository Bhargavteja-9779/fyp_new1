#!/usr/bin/env python3
"""Second, independent source for submission->acceptance time: Crossref publication-history assertions.
Used only for journals whose PubMed records lack received/accepted dates (T&F, ASM, Cambridge, ...).
A random sample (Crossref `sample=`) of research articles published in the window is drawn per ISSN."""
import json, sys, time, statistics, urllib.parse, urllib.request
from datetime import date
WINDOW = "from-pub-date:2024-07-01,until-pub-date:2025-12-15,type:journal-article"
def get(url):
    for i in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "journal-timeline-check/1.0"}), timeout=120).read())
        except Exception: time.sleep(3 * (i + 1))
    return None
def parse(v):
    try:
        y, m, d = (v.strip().split("T")[0].split(" ")[0].split("-") + ["1", "1"])[:3]
        return date(int(y), int(m), int(d))
    except Exception: return None
def run(name, issn, n=400):
    items = []
    for off in range(0, n, 100):  # most recent records in the window, paged (no random sampling: Crossref `sample` times out)
        q = urllib.parse.urlencode({"filter": f"issn:{issn},{WINDOW}", "rows": 100, "offset": off, "sort": "published", "order": "desc", "select": "DOI,assertion,type"})
        j = get("https://api.crossref.org/works?" + q)
        if not j: break
        items += j["message"]["items"]
        if len(j["message"]["items"]) < 100: break
        time.sleep(0.5)
    if not items: return {"journal": name, "issn": issn, "error": "no response"}
    j = {"message": {"items": items}}
    d = []
    for it in j["message"]["items"]:
        rec = acc = None
        for a in it.get("assertion", []) or []:
            nm = (a.get("name") or "").lower(); lb = (a.get("label") or "").lower()
            val = a.get("value", "")
            if nm == "received" or lb == "received": rec = parse(val.replace("Received", "").strip()) or rec
            if nm == "accepted" or lb == "accepted": acc = parse(val.replace("Accepted", "").strip()) or acc
        if rec and acc and acc >= rec: d.append((acc - rec).days)
    out = {"journal": name, "issn": issn, "sampled": len(j["message"]["items"]), "with_both_dates": len(d)}
    if len(d) >= 20:
        d.sort(); q = statistics.quantiles(d, n=4)
        out.update(median=statistics.median(d), q1=q[0], q3=q[2], pct_le_72=round(100 * sum(x <= 72 for x in d) / len(d), 1))
    return out
if __name__ == "__main__":
    J = [("Emerging Microbes & Infections", "2222-1751"), ("Gut Microbes", "1949-0976"), ("Virulence", "2150-5594"),
         ("mSystems", "2379-5077"), ("J Clin Microbiol", "0095-1137"),
         ("Microbiology Spectrum", "2165-0497"), ("Microbial Genomics", "2057-5858"), ("Antimicrob Agents Chemother", "0066-4804"),
         ("mBio", "2150-7511"), ("Epidemiology & Infection", "0950-2688"), ("Eurosurveillance", "1560-7917"),
         ("Emerging Infectious Diseases", "1080-6040"), ("Annals of Medicine", "0785-3890"), ("Frontiers in Microbiology", "1664-302X"),
         ("Int J Infect Dis (control)", "1201-9712"), ("J Antimicrob Chemother (control)", "0305-7453")]
    res = []
    for n, i in J:
        r = run(n, i); res.append(r); print(json.dumps(r), flush=True)
    json.dump(res, open("crossref_timeline_summary.json", "w"), indent=1)
