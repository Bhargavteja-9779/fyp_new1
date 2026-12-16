"""Fills {{key}} placeholders in REVIEW/src/*.md from the machine-generated result files (manuscript/build/collect_numbers.py) and writes REVIEW/*.md.
Reviews therefore quote the same numbers as the manuscript.  A missing key aborts the build.  Run:  python REVIEW/build_reviews.py"""
import pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "manuscript" / "build"))
import collect_numbers
V, _ = collect_numbers.build()
import json
_br = HERE.parent / "manuscript" / "build_report.json"      # word counts written by build_manuscript.py (rebuild the manuscript first)
if _br.exists():
    for _k in ("abstract_words", "importance_words", "n_citations", "n_numeric_claims"): V[_k] = str(json.load(open(_br))[_k])
def fill(t, name):
    def sub(m):
        k = m.group(1)
        if k not in V: raise KeyError(f"{name}: unknown key {k}")
        v = str(V[k]); return v.replace("-", "−", 1) if re.match(r"^-\d", v) else v
    return re.sub(r"\{\{([^}]+)\}\}", sub, t)
n = 0
for f in sorted((HERE / "src").glob("*.md")):
    (HERE / f.name).write_text(fill(f.read_text(), f.name)); n += 1
print("wrote", n, "review files")
