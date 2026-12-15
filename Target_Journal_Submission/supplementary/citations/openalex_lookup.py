import sys, json, urllib.parse, urllib.request, time
def q(title):
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": title, "per-page": 3, "select": "id,doi,title,publication_year,authorships,primary_location"})
    req = urllib.request.Request(url, headers={"User-Agent": "citation-check/1.0"})
    for _ in range(3):
        try: return json.load(urllib.request.urlopen(req, timeout=40))["results"]
        except Exception as e: time.sleep(2); err = e
    return [{"title": "ERROR " + str(err)}]
for t in [l.strip() for l in open(sys.argv[1]) if l.strip()]:
    print("===", t)
    for r in q(t):
        au = ", ".join((a["author"]["display_name"].split()[-1]) for a in r.get("authorships", [])[:3])
        src = ((r.get("primary_location") or {}).get("source") or {}).get("display_name")
        print("  ", r.get("doi"), "|", au, "|", r.get("publication_year"), "|", (r.get("title") or "")[:90], "|", src)
