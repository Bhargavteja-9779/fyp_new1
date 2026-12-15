"""Citation audit (review round 9).  (1) Re-query Crossref for every DOI in references_verified.json and compare title, first-author family name,
year and container title with the metadata stored by build_refs.py.  (2) Fetch PubMed abstracts (esearch by DOI -> efetch) for every content-bearing
reference that has none stored.  Output: citation_audit.json and abstracts_pubmed_full.json.  Requests are spaced to respect rate limits."""
import json, pathlib, re, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
HERE = pathlib.Path(__file__).resolve().parent; CIT = HERE.parent.parent / "supplementary" / "citations"
UA = {"User-Agent": "citation-audit/1.0 (research reproducibility check)"}
def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return r.read()
        except Exception as e:
            if i == tries - 1: return None
            time.sleep(5 * (i + 1))
refs = json.load(open(CIT / "references_verified.json"))["doi"]; stored = json.load(open(CIT / "crossref_metadata.json"))
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", re.sub(r"<[^>]+>", "", t or "").lower()).strip()
audit = {}
for k, doi in refs.items():
    raw = get("https://api.crossref.org/works/" + urllib.parse.quote(doi)); time.sleep(1.5)
    if raw is None: audit[k] = dict(doi=doi, live="unreachable"); continue
    m = json.loads(raw)["message"]; s = stored.get(k, {})
    f = lambda d: (norm((d.get("title") or [""])[0]), (d.get("author") or [{}])[0].get("family"), (d.get("issued", {}).get("date-parts") or [[None]])[0][0], norm((d.get("container-title") or [""])[0]))
    lv, st = f(m), f(s)
    audit[k] = dict(doi=doi, live_title=lv[0], first_author=lv[1], year=lv[2], journal=lv[3], match_title=lv[0] == st[0], match_author=lv[1] == st[1], match_year=lv[2] == st[2], match_journal=lv[3] == st[3])
json.dump(audit, open(HERE / "citation_audit.json", "w"), indent=1)
bad = {k: v for k, v in audit.items() if not all(v.get(x, False) for x in ("match_title", "match_year", "match_journal"))}
print("DOIs checked:", len(audit), "| any mismatch on title/year/journal:", len(bad)); [print(" ", k, v) for k, v in bad.items()]
# abstracts
have = json.load(open(CIT / "abstracts_pubmed.json")); out = dict(have)
for k, doi in refs.items():
    if k in out: continue
    raw = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&term=" + urllib.parse.quote(doi + "[AID]")); time.sleep(0.5)
    if raw is None: continue
    ids = json.loads(raw)["esearchresult"]["idlist"]
    if not ids: out[k] = dict(pmid=None, abstract=None); continue
    x = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id=" + ids[0]); time.sleep(0.5)
    if x is None: continue
    root = ET.fromstring(x); ab = " ".join("".join(t.itertext()) for t in root.iter("AbstractText"))
    out[k] = dict(pmid=ids[0], abstract=ab or None)
json.dump(out, open(HERE / "abstracts_pubmed_full.json", "w"), indent=1)
print("abstracts:", sum(1 for v in out.values() if v.get("abstract")), "of", len(out), "| missing:", [k for k, v in out.items() if not v.get("abstract")])
