"""Final consistency audit (brief phase 34) of the built DOCX files.  Reads the DOCX (not the template), so it checks what the editor will see.
Prints PASS/FAIL per check and writes consistency_audit.json.  Usage: python consistency_audit.py"""
import json, pathlib, re, subprocess, sys
TJS = pathlib.Path(__file__).resolve().parents[2]; HERE = pathlib.Path(__file__).resolve().parent
def text(p): return subprocess.run(["pandoc", str(p), "-t", "plain", "--wrap=none"], capture_output=True, text=True, check=True).stdout
MAIN = text(TJS / "manuscript" / "Final_Manuscript.docx"); SUPP = text(TJS / "supplementary" / "Supplementary_Material.docx")
res = []
def check(name, ok, detail=""): res.append(dict(check=name, ok=bool(ok), detail=detail)); print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))

# 1 unresolved template syntax / NaN / TODO
bad = [m for m in re.findall(r"\{\{[^}]*\}\}|\[\[[^\]]*\]\]|\bnan\b|\bNaN\b|TODO|XXX", MAIN + SUPP)]
check("no unresolved placeholders, NaN or TODO", not bad, str(bad[:5]))
# 2 abstract / importance limits (assumed mBio limits; NOT verified)
ab = re.search(r"ABSTRACT\s*\n+(.*?)\n+IMPORTANCE", MAIN, re.S); im = re.search(r"IMPORTANCE\s*\n+(.*?)\n+INTRODUCTION", MAIN, re.S)
wa, wi = len(ab.group(1).split()), len(im.group(1).split())
check("abstract <= 250 words (assumed limit)", wa <= 250, f"{wa} words"); check("importance <= 150 words (assumed limit)", wi <= 150, f"{wi} words")
# 3 tables and figures: every referenced one has a caption, every caption is referenced
cap_t = set(re.findall(r"^Table (\d+)\.", MAIN, re.M)); ref_t = set(re.findall(r"(?<![\w])Table (\d+)(?![\w.])", re.sub(r"Supplementary Table S\d+\w*", "", MAIN)))
cap_f = set(re.findall(r"^Fig\. (\d+)\.", MAIN, re.M)); ref_f = set(re.findall(r"Fig\. (\d+)", MAIN))
check("every table cited in the text has a caption, and vice versa", ref_t <= cap_t and cap_t <= ref_t, f"captions {sorted(cap_t)} cited {sorted(ref_t)}")
check("every figure cited in the text has a caption, and vice versa", ref_f <= cap_f and cap_f <= ref_f, f"captions {sorted(cap_f)} cited {sorted(ref_f)}")
# 4 order of first citation of tables/figures follows numbering
def first_order(pat, s):
    seen = []
    for m in re.finditer(pat, s):
        if m.group(1) not in seen: seen.append(m.group(1))
    return seen
body = MAIN.split("REFERENCES")[0]; body_nosupp = re.sub(r"Supplementary (Table|Fig\.) S\d+\w*", "", body)
check("tables are first cited in numerical order", first_order(r"Table (\d+)(?![\w.]*\d)", body_nosupp) == sorted(first_order(r"Table (\d+)(?![\w.]*\d)", body_nosupp), key=int), str(first_order(r"Table (\d+)", body_nosupp)))
check("figures are first cited in numerical order", first_order(r"Fig\. (\d+)", body_nosupp) == sorted(first_order(r"Fig\. (\d+)", body_nosupp), key=int), str(first_order(r"Fig\. (\d+)", body_nosupp)))
# 5 supplementary items cited in the main text exist in the supplement
cited_s = set(re.findall(r"Supplementary (?:Table|Fig\.) (S\d+[A-Z]?)", MAIN)); have_s = set(re.findall(r"^(?:Table|Fig\.) (S\d+[A-Z]?)\.", SUPP, re.M))
missing = sorted(x for x in cited_s if x not in have_s and not any(h.startswith(x) for h in have_s))
check("every supplementary table/figure cited in the main text exists in the supplement", not missing, f"cited {len(cited_s)}, missing {missing}")
# 6 reference list: sequential, every number cited, every cited number present
refs = re.findall(r"^(\d+)\. ", MAIN.split("REFERENCES")[1], re.M); nref = len(refs)
cited = set(int(n) for grp in re.findall(r"\((\d{1,2}(?:[,–-]\s*\d{1,2})*)\)", body) for n in re.findall(r"\d+", grp.replace("–", "-")) )
check("reference list numbered 1..n without gaps", refs == [str(i) for i in range(1, nref + 1)], f"{nref} references")
check("citation numbers in text are within the list", max(cited) <= nref if cited else True, f"max cited {max(cited) if cited else None}")
# 7 inflated language
infl = [w for w in ("revolutionary", "perfect", "guarantee", "unprecedented", "100% accurate", "solves the problem", "novel framework", "state-of-the-art") if w in MAIN.lower()]
check("no inflated claims", not infl, str(infl))
# 8 placeholders the authors must complete are present and listed
ph = sorted(set(re.findall(r"\[[^\]]*(?:authors?|complete|to be)[^\]]*\]", MAIN + SUPP, re.I)))
print("INFO  author-completion placeholders:", len(ph)); [print("      ", p[:120]) for p in ph]
# 9 equations present and numbered
check("equations (1)-(3) present", all(f"({i})" in MAIN for i in (1, 2, 3)))
# 10 numeric-claim map: every claim has a source
import csv
cm = list(csv.DictReader(open(TJS / "manuscript" / "claim_evidence_map.csv")))
nosrc = [r for r in cm if not r.get("source")]
check("every numeric claim in the map has a result-file source", not nosrc, f"{len(cm)} claims, {len(nosrc)} without source")
json.dump(res, open(HERE / "consistency_audit.json", "w"), indent=1)
sys.exit(0 if all(r["ok"] for r in res) else 1)
