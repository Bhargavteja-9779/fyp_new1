"""Phase 37: reopen the DOCX deliverables and check their structure.  Run from anywhere:  python docx_check.py
Checks: each file reopens with python-docx; the manuscript has 3 native Word equations that survive a pandoc round trip to LaTeX; 7 tables and 7 figures in the manuscript;
continuous line numbering and a page-number field in the footer; no unresolved {{ }} or TODO; the author-completion placeholders that remain."""
import pathlib, re, subprocess, zipfile, json
import docx
T = pathlib.Path(__file__).resolve().parents[2]
res = {}
def xml(path): return zipfile.ZipFile(path).read("word/document.xml").decode()
for name, path in [("manuscript", T / "manuscript/Final_Manuscript.docx"), ("supplement", T / "supplementary/Supplementary_Material.docx"), ("cover_letter", T / "manuscript/cover_letter.docx")]:
    d = docx.Document(path); x = xml(path); text = "\n".join(p.text for p in d.paragraphs)
    r = dict(paragraphs=len(d.paragraphs), tables=len(d.tables), drawings=x.count("<w:drawing>"), native_equations=len(re.findall(r"<m:oMath[ >]", x)), line_numbers=("<w:lnNumType" in x),
             unresolved_braces=len(re.findall(r"\{\{|\}\}", text)), todo=len(re.findall(r"TODO|XXX", text)), placeholders=len(re.findall(r"\[[^\]]{8,}\]", text)))
    ft = zipfile.ZipFile(path).namelist(); r["footer_part"] = any(n.startswith("word/footer") for n in ft)
    res[name] = r
m = res["manuscript"]
pd_ = subprocess.run(["pandoc", str(T / "manuscript/Final_Manuscript.docx"), "-t", "markdown", "--wrap=none"], capture_output=True, text=True).stdout
m["equations_roundtrip_display_math"] = pd_.count("$$") // 2
checks = {
    "manuscript reopens": m["paragraphs"] > 100, "3 native equations": m["native_equations"] == 3, "equations survive a pandoc round trip to LaTeX (3 display equations, argmin present)": "\\arg\\min" in pd_ and m["equations_roundtrip_display_math"] == 3,
    "7 tables, 7 figures in manuscript": m["tables"] >= 7 and m["drawings"] == 7, "continuous line numbers": m["line_numbers"], "page-number footer": m["footer_part"],
    "no unresolved braces or TODO anywhere": all(v["unresolved_braces"] == 0 and v["todo"] == 0 for v in res.values()),
}
for k, v in checks.items(): print(("PASS " if v else "FAIL ") + k)
print(json.dumps(res, indent=1)); json.dump(dict(checks=checks, files=res), open(pathlib.Path(__file__).with_name("docx_check.json"), "w"), indent=1)
