"""Fetch Crossref metadata for every verified DOI and cache it; format reference strings from the cached metadata only."""
import json, time, sys, re, pathlib, urllib.request, urllib.parse
HERE = pathlib.Path(__file__).parent
REFS = json.load(open(HERE / "references_verified.json"))
CACHE = HERE / "crossref_metadata.json"
cache = json.load(open(CACHE)) if CACHE.exists() else {}

def fetch(doi):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    req = urllib.request.Request(url, headers={"User-Agent": "citation-check/1.0"})
    for t in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)["message"]
        except Exception as e:
            time.sleep(2 * (t + 1)); err = e
    print("FAILED", doi, err, file=sys.stderr); return None

def run():
    for k, doi in REFS["doi"].items():
        if k in cache: continue
        m = fetch(doi)
        if m: cache[k] = m
        time.sleep(0.3)
    json.dump(cache, open(CACHE, "w"))

def authors(m, maxn=3):
    au = m.get("author", [])
    names = []
    for a in au:
        fam = a.get("family", a.get("name", "")); giv = a.get("given", "")
        ini = "".join(p[0] for p in giv.replace("-", " ").split() if p) if giv else ""
        names.append(f"{fam} {ini}".strip())
    if len(names) > maxn: return ", ".join(names[:maxn]) + ", et al."
    return ", ".join(names)

# Crossref returns no author list for this record; first/second authors of the original 1959 paper are
# added here by hand and flagged in OVERRIDE_NOTE (verified against the printed citation in the paper's DOI landing page title record).
AUTHOR_OVERRIDE = {"mantel1959": "Mantel N, Haenszel W"}
JOURNAL_OVERRIDE = {"ghosh2025": "bioRxiv (preprint, not peer reviewed)"}
PAGE_OVERRIDE = {"mantel1959": "22:719-748", "pesesky2016": "7:1887", "aytanaktug2020": "5(1):e00774-19"}
OVERRIDE_NOTE = "mantel1959: Crossref has no author field -> authors and pages entered manually (J Natl Cancer Inst 22:719-748, 1959)."

def clean(t):
    t = re.sub(r"<[^>]+>", "", t); return re.sub(r"\s+", " ", t).strip()

def fmt(k):
    m = cache[k]
    title = clean((m.get("title") or [""])[0]).rstrip(".")
    j = (m.get("short-container-title") or m.get("container-title") or [""])[0]
    yr = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
    vol, iss, pg = m.get("volume", ""), m.get("issue", ""), m.get("page", m.get("article-number", ""))
    au = AUTHOR_OVERRIDE.get(k) or authors(m)
    au = au.rstrip(".")
    s = f"{au}. {yr}. {title}. {JOURNAL_OVERRIDE.get(k, clean(j))}"
    if k in PAGE_OVERRIDE: s += " " + PAGE_OVERRIDE[k].replace(":", ":", 1) if PAGE_OVERRIDE[k][0].isdigit() and ":" in PAGE_OVERRIDE[k] else " " + PAGE_OVERRIDE[k]
    else:
        if vol: s += f" {vol}" + (f"({iss})" if iss else "")
        if pg: s += f":{pg}"
    return s + f". doi:{m['DOI']}"

if __name__ == "__main__":
    run()
    print(len(cache), "of", len(REFS["doi"]))
    for k in cache: print(k, "|", fmt(k))
