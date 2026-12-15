"""Look up candidate references in Crossref (bibliographic query) and print the best matches for MANUAL confirmation.
Nothing is added to the bibliography automatically; verified entries are recorded in references_verified.json by hand-check."""
import sys, json, urllib.parse, urllib.request, time
def lookup(q, rows=3):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": q, "rows": rows, "select": "DOI,title,author,issued,container-title,type,volume,page,article-number"})
    req = urllib.request.Request(url, headers={"User-Agent": "citation-check/1.0 (research tooling)"})
    for _ in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=40))["message"]["items"]
        except Exception as e:
            time.sleep(2); err = e
    return [{"error": str(err)}]
if __name__ == "__main__":
    for q in [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]:
        print("=== ", q)
        for it in lookup(q):
            if "error" in it: print("   ERROR", it["error"]); continue
            au = ", ".join(a.get("family", "?") for a in it.get("author", [])[:3]) + (" et al." if len(it.get("author", [])) > 3 else "")
            yr = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
            print(f"   {it['DOI']} | {au} | {yr} | {(it.get('title') or ['?'])[0][:110]} | {(it.get('container-title') or ['?'])[0][:40]}")
