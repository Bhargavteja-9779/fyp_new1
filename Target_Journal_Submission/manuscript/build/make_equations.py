"""One-off helper (needs pandoc): converts the three display equations of the manuscript from LaTeX to Office Math (OMML) and stores them in equations.json,
which build_manuscript.py embeds as native, editable Word equations.  Re-run only if an equation changes:  python make_equations.py"""
import json, pathlib, re, subprocess, tempfile, zipfile
HERE = pathlib.Path(__file__).resolve().parent
EQ = {
    "1": r"x^{A}_{ia}=\mathrm{I}(a\in E_i),\quad x^{H}_{ih}=\mathrm{I}(\exists\, e\in E_i:\ h\in H(e)),\quad x^{K}_{ik}=\mathrm{I}(\exists\, e\in E_i:\ k\in K(e))",
    "2": r"\tilde{x}^{(1)}_{i}=x_i;\quad \tilde{x}^{(r)A}_{ia}=m^{(r)}_{ia}\,x^{A}_{ia},\quad m^{(r)}_{ia}\sim\mathrm{Bernoulli}(1-p),\quad r=2,\dots,K",
    "3": r"(\hat{w},\hat{b})=\underset{w,b}{\arg\min}\ \tfrac{1}{2}\Vert w\Vert^{2}+C\,\frac{1}{K}\sum_{r=1}^{K}\sum_{i=1}^{n}c_{y_i}\log\bigl(1+\exp(-s_i(w\cdot\tilde{x}^{(r)}_{i}+b))\bigr)",
}
out = {}
for k, tex in EQ.items():
    with tempfile.TemporaryDirectory() as d:
        md = pathlib.Path(d) / "e.md"; md.write_text("$" + tex + "$\n"); docx = pathlib.Path(d) / "e.docx"
        subprocess.run(["pandoc", str(md), "-o", str(docx)], check=True)
        x = zipfile.ZipFile(docx).read("word/document.xml").decode()
    m = re.search(r"<m:oMath>.*?</m:oMath>", x, re.S); assert m, k
    out[k] = dict(latex=tex, omml=m.group(0))
(HERE / "equations.json").write_text(json.dumps(out, indent=1)); print("wrote equations.json", {k: len(v["omml"]) for k, v in out.items()})
