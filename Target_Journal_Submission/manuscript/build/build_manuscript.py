#!/usr/bin/env python3
"""Build Final_Manuscript.docx (+ claim_evidence_map.csv) and Supplementary_Material.docx from the result files.

Every {{key}} in manuscript_text.py is resolved from collect_numbers.build(); an unknown key aborts the build.
Run:  python manuscript/build/build_manuscript.py
"""
import csv, json, math, pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
TJS = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(TJS / "supplementary" / "citations"))
import pandas as pd
from collect_numbers import build
from docx_render import Doc, add_runs
import manuscript_text as MT
import build_refs
EQUATIONS = json.load(open(pathlib.Path(__file__).resolve().parent / "equations.json"))     # Office Math for the display equations (make_equations.py)

FIG, TAB, RES = TJS / "figures", TJS / "tables", TJS / "results"
V, SRC = build()
REFJ = json.load(open(TJS / "supplementary/citations/references_verified.json"))
CLAIMS, MISSING = [], set()
CITE_ORDER = []

# ---------------------------------------------------------------- templating
def fill(text, where):
    def sub(m):
        k = m.group(1)
        if k not in V:
            MISSING.add(k); return "??" + k + "??"
        CLAIMS.append(dict(section=where, context=text[:70].replace("\n", " "), key=k, value=V[k], source=SRC.get(k, "")))
        return re.sub(r"(?<![\w.])-(?=\d)", "−", V[k])
    return re.sub(r"\{\{([^}]+)\}\}", sub, text).replace("= <", "<")

def cite_key_text(k):
    return k

def number_cites(text):
    """[[a,b]] -> (n1, n2) in order of first appearance (ASM-style numbered parentheses)."""
    def sub(m):
        keys = [x.strip() for x in m.group(1).split(",")]
        nums = []
        for k in keys:
            if k not in REFJ["doi"] and k not in REFJ["no_doi_openalex_confirmed"]:
                MISSING.add("REF:" + k); nums.append(0); continue
            if k not in CITE_ORDER: CITE_ORDER.append(k)
            nums.append(CITE_ORDER.index(k) + 1)
        nums = sorted(set(nums)); out = []; i = 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1: j += 1
            out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ", ".join(str(n) for n in nums[i:j + 1])); i = j + 1
        return "(" + ", ".join(out) + ")"
    return re.sub(r"\[\[([^\]]+)\]\]", sub, text)

def prep(text, where):
    return number_cites(fill(text, where))

def words(t):
    return len(re.sub(r"<[^>]+>", "", t).split())

# ---------------------------------------------------------------- tables
DISPLAY = {"R1": "R1 catalogue rule", "R1b": "R1b catalogue rule (post hoc)", "R2": "R2 calibrated rule", "LR-A": "LR-A", "RF-A": "RF-A", "GBT-A": "GBT-A",
           "MLP-A": "MLP-A", "LR-H": "LR-H", "GBT-MR": "GBT-MR", "Proposed": "Proposed"}

def pnum(x):
    x = float(x)
    if x < 1e-4: return "<0.0001"
    return f"{x:.4f}" if x < 0.01 else f"{x:.3f}"

def table1():
    d = pd.read_csv(TAB / "table1_dataset.csv")
    rows = []
    for _, r in d.iterrows():
        if r["Species"] == "Total":
            rows.append(["Total", f"{int(r['Isolates']):,}", f"{int(r['Pairs'])}", f"{int(r['Labelled_calls']):,}", "", "", ""]); continue
        sp = r["Species"].replace("Escherichia coli Shigella", "<i>E. coli</i>/<i>Shigella</i>").replace("Pseudomonas aeruginosa", "<i>P. aeruginosa</i>") \
            .replace("Staphylococcus aureus", "<i>S. aureus</i>").replace("Neisseria gonorrhoeae", "<i>N. gonorrhoeae</i>")
        if sp in ("Klebsiella", "Salmonella", "Acinetobacter", "Campylobacter"): sp = f"<i>{sp}</i>"
        rows.append([sp, f"{int(r['Isolates']):,}", f"{int(r['Pairs'])}", f"{int(r['Labelled_calls']):,}", f"{r['Resistant_fraction']:.3f}",
                     f"{int(r['Year_median'])} ({int(r['Year_min'])}–{int(r['Year_max'])})", f"{r['Frac_in_SNP_cluster']:.2f}"])
    return ["Species group", "Isolates", "Pairs", "Labelled calls", "Resistant fraction", "Median year (range)", "In SNP cluster"], rows, [1.45, 0.75, 0.5, 0.85, 0.85, 1.25, 0.85], \
        ["l", "r", "r", "r", "r", "c", "r"]

def table2():
    hdr = ["Model", "Type", "Features", "Settings"]
    rows = [["R1", "Catalogue rule", "Core elements", "A-priori drug-to-mechanism table; no training"],
            ["R1b (post hoc)", "Catalogue rule", "Core elements", "R1 plus removal of eligible alleles with training PPV < 0.5"],
            ["R2", "Calibrated rule", "Class tokens", "Tokens kept if training PPV ≥ 0.5 and support ≥ 5"],
            ["LR-A", "Logistic regression", "A", "L2, C = 1, balanced weights"],
            ["RF-A", "Random forest", "A", "200 trees, balanced subsample"],
            ["GBT-A", "LightGBM", "A", "200 trees, 15 leaves, learning rate 0.05"],
            ["MLP-A", "Neural network", "A", "64 hidden units, dropout 0.2, 40 epochs"],
            ["LR-H", "Logistic regression", "H + K", "As LR-A, no allele-level feature"],
            ["GBT-MR", "LightGBM", "A + H + K", "As GBT-A"],
            ["Proposed", "Logistic regression with allele masking", "A + H + K", "5 copies of training set, p = 0.3, weight 1/5, C = 1"]]
    return hdr, rows, [1.05, 1.6, 0.85, 3.0], ["l", "l", "l", "l"]

def table3():
    d = pd.read_csv(TAB / "table2_main_balanced_accuracy.csv")
    cols = [c for c in d.columns if c.startswith("BA ")]
    best = {c: max(range(len(d)), key=lambda i: float(d[c].iloc[i].split()[0])) for c in cols}
    rows = []
    for i, r in d.iterrows():
        row = [DISPLAY.get(r["Model"], r["Model"])]
        for c in cols:
            v = r[c].replace("-", "–"); row.append(f"<b>{v}</b>" if best[c] == i else v)
        rows.append(row)
    return ["Model", "Random", "Cluster-disjoint", "Temporal", "Unseen allele"], rows, [1.7, 1.2, 1.2, 1.2, 1.2], ["l", "c", "c", "c", "c"]

def table4():
    d = pd.read_csv(TAB / "table3_confirmatory.csv")
    rows = []
    for _, r in d.iterrows():
        comp = r["Comparison"].replace("Proposed vs ", "")
        rows.append([r["Hypothesis"], r["Regime"].title() if r["Regime"] != "NOVEL" else "Unseen allele", comp, str(int(r["Pairs"])), f"{r['Mean BA (Proposed)']:.3f}",
                     f"{r['Mean BA (comparator)']:.3f}", f"{r['HL diff']:+.3f}", r["HL 95% CI"].replace(" to ", " to ").replace("-", "−"), r["Wins/Ties/Losses"], pnum(r["p (Holm)"])])
    return ["Hyp.", "Regime", "Comparator", "Pairs", "BA Proposed", "BA comp.", "HL diff.", "HL 95% CI", "W/T/L", "p (Holm)"], rows, \
        [0.4, 0.8, 0.75, 0.45, 0.65, 0.6, 0.6, 0.95, 0.7, 0.6], ["l", "l", "l", "r", "r", "r", "r", "c", "c", "r"]

def table5():
    d = pd.read_csv(TAB / "table4_ablation.csv")
    rows = [[r["Variant"]] + [str(r[c]).replace("-", "–") for c in ("BA GROUP", "BA TEMPORAL", "BA NOVEL")] for _, r in d.iterrows()]
    for m, nm in (("Proposed-shuf", "A+H+K, shuffled hierarchy, with masking (negative control)"), ("LR-H-shuf", "H+K, shuffled hierarchy (negative control)")):
        rows.append([nm] + [V[f"neg_mean_{m}_{sp}_ci"].replace("(", "(").replace("–", "–") for sp in ("GROUP", "TEMPORAL", "NOVEL")])
    return ["Variant", "Cluster-disjoint", "Temporal", "Unseen allele"], rows, [2.3, 1.4, 1.4, 1.4], ["l", "c", "c", "c"]

def table6():
    f = pd.read_csv(RES / "family_recall.csv"); f = f[f.n_pairs >= 5].sort_values("n_resistant_carrier_draws", ascending=False).head(12)
    rows = []
    for _, r in f.iterrows():
        ex = ", ".join(a.replace("=POINT", "") for a in str(r.example_alleles).split(", ")[:2])
        fam = r.family.replace("_rRNA", "")
        rows.append([f"<i>{fam}</i>", str(int(r.n_pairs)), f"{int(r.n_resistant_carrier_draws):,}", ex, f"{100 * r['recall_Proposed']:.0f}", f"{100 * r['recall_LR-A']:.0f}",
                     f"{100 * r['recall_GBT-A']:.0f}", f"{100 * r['recall_R1']:.0f}"])
    return ["Gene family", "Pairs", "Carrier draws", "Example withheld alleles", "Proposed", "LR-A", "GBT-A", "R1"], rows, [1.0, 0.45, 0.75, 1.9, 0.65, 0.5, 0.55, 0.4], \
        ["l", "r", "r", "l", "r", "r", "r", "r"]

def _r3():
    return json.load(open(RES / "review3_stats.json"))

def table7():
    R3 = _r3()
    sel = {(r["split"], r["model"], r["rule"], int(round(100 * r["coverage"])), r["metric"]): r["mean"] for r in R3["E4_selective_means"]}
    e5 = {(r["split"], r["model"], r["design"], r["variant"], r["metric"]): r["mean"] for r in R3["E5_means"]}
    e6 = {(r["model"], r["k"], r["metric"]): r["mean"] for r in R3["E6_means"]}
    cols = [("NOVEL", "Proposed"), ("NOVEL", "LR-A"), ("TEMPORAL", "Proposed"), ("TEMPORAL", "LR-A")]
    rows = [["<b>A. Balanced error of retained calls</b>", "", "", "", ""]]
    for lab, rule, cov in [("No abstention", "NONE", 100), ("Withhold random 10%", "RAND", 90), ("Withhold 10% by novelty level", "LEVEL", 90),
                           ("Withhold 10% by confidence", "CONF", 90), ("Withhold 10% by confidence + 0.5 × level", "COMB_l0.5", 90)]:
        rows.append([lab] + [f"{sel[(sp, m, rule, cov, 'ber')]:.3f}" for sp, m in cols])
    rows.append(["<b>B. Coverage of resistant isolates by conformal sets</b>", "", "", "", ""])
    for lab, des in [("Random calibration (25% of training)", "RAND"), ("Shift-simulating calibration", "SIM"), ("Most recent 25% of training", "LAST")]:
        rows.append([lab] + [(f"{e5[(sp, m, des, 'mondrian', 'cov_R')]:.3f}" if (sp, m, des, "mondrian", "cov_R") in e5 else "–") for sp, m in cols])
    rows.append(["<b>C. Balanced accuracy after adding k labelled carriers</b>", "", "", "", ""])
    for k in (0, 1, 3, 10):
        rows.append([f"k = {k}"] + [(f"{e6[(m, k, 'ba')]:.3f}" if sp == "NOVEL" else "–") for sp, m in cols])
    return ["Measure", "Unseen alleles: Proposed", "Unseen alleles: LR-A", "Temporal: Proposed", "Temporal: LR-A"], rows, [2.5, 1.0, 1.0, 1.0, 1.0], ["l", "r", "r", "r", "r"]

TABLES = {"table1": table1, "table2": table2, "table3": table3, "table4": table4, "table5": table5, "table6": table6, "table7": table7}
TABLE_LABEL = {f"table{i}": f"Table {i}" for i in range(1, 8)}

# ---------------------------------------------------------------- references
def ref_string(k):
    if k in REFJ["doi"]:
        return build_refs.fmt(k)
    return REFJ["no_doi_openalex_confirmed"][k]

# ---------------------------------------------------------------- main document
def build_main(out):
    d = Doc(line_numbers=True, body_size=11, line_spacing=1.3)
    d.title(MT.TITLE)
    d.para("[Author names, affiliations and corresponding-author details to be completed by the submitting author]", italic=True, size=10)
    d.para("<b>Running title:</b> " + MT.RUNNING_TITLE, size=10, space_after=2)
    d.para("<b>Keywords:</b> " + MT.KEYWORDS, size=10)
    ab = prep(MT.ABSTRACT, "Abstract"); im = prep(MT.IMPORTANCE, "Importance")
    wc_ab, wc_im = words(ab), words(im)
    d.h1("ABSTRACT"); d.para(ab, align="justify")
    d.h1("IMPORTANCE"); d.para(im, align="justify")
    sec = "Introduction"; fig_seen, tab_seen = [], []
    for blk in MT.BODY:
        kind = blk[0]
        if kind == "h1":
            sec = blk[1]; d.h1(fill(blk[1], sec))
        elif kind == "h2":
            sec = sec.split(" / ")[0] + " / " + blk[1]; d.h2(fill(blk[1], sec))
        elif kind == "p":
            d.para(prep(blk[1], sec), align="justify")
        elif kind == "eq":
            d.equation(blk[1], blk[2], omml=EQUATIONS.get(str(blk[2]), {}).get("omml"))
        elif kind == "fig":
            _, fn, label, cap = blk
            d.figure(FIG / fn, prep(cap, sec), label=label); fig_seen.append(label)
        elif kind == "table":
            hdr, rows, w, al = TABLES[blk[1]]()
            d.table(hdr, rows, caption=prep(MT.TABLE_CAPTIONS[blk[1]], sec), label=TABLE_LABEL[blk[1]], col_widths=w, align=al,
                    font_size=8 if blk[1] == "table4" else 8.5, bold_last_row=(blk[1] == "table1")); tab_seen.append(blk[1])
    d.h1("REFERENCES")
    for i, k in enumerate(CITE_ORDER, 1):
        p = d.para(f"{i}. " + ref_string(k), size=9.5, space_after=2)
        p.paragraph_format.left_indent = __import__("docx").shared.Inches(0.3); p.paragraph_format.first_line_indent = -__import__("docx").shared.Inches(0.3)
    d.save(out)
    return wc_ab, wc_im

# ---------------------------------------------------------------- supplementary document
def fmt_cell(col, v):
    if isinstance(v, bool): return "yes" if v else "no"
    if isinstance(v, (int,)) or (isinstance(v, float) and float(v).is_integer() and abs(v) > 20): return f"{int(v):,}"
    if isinstance(v, float):
        if math.isnan(v): return "n/a"
        if col.lower().startswith(("p ", "p_", "wilcoxon_p", "cmh_p", "breslow", "tost", "holm")) or col in ("p", "p_lower", "p_upper"): return pnum(v)
        return f"{v:.3f}" if abs(v) >= 0.01 or v == 0 else f"{v:.4f}"
    return str(v).replace("-", "–") if re.match(r"^[-\d. ()]+$", str(v)) else str(v).replace("_", " ")

SHORT = {"wilcoxon_p": "p", "wilcoxon_p_bh": "p (BH)", "losses": "L", "wins": "W", "ties": "T", "mean_diff": "mean diff", "hl_lo": "HL lo", "hl_hi": "HL hi",
         "mean BA (Proposed)": "BA Prop.", "mean BA (LR-A)": "BA LR-A", "Hypothesis": "Hyp.", "equivalent": "equiv.", "ci_within_margin": "CI in margin",
         "cluster_mate_share_mean": "same-cluster share", "identical_genotype_share_mean": "identical-genotype share", "twin_label_agreement_mean": "twin phenotype agreement"}

def e1x(R2, split, model, metric):
    return next(r["mean"] for r in R2["E1_means"] if r["split"] == split and r["model"] == model and r["metric"] == metric)

def csv_table(doc, path, caption, label, widths=None, size=7.5, cols=None, rename=None, drop_rows=None, landscape=False):
    d = pd.read_csv(path)
    if cols: d = d[cols]
    if drop_rows is not None: d = d[drop_rows(d)]
    rn = {**SHORT, **(rename or {})}
    hdr = [rn.get(c, c.replace("_", " ")) for c in d.columns]
    rows = [[fmt_cell(c, v) for c, v in zip(d.columns, r)] for r in d.itertuples(index=False, name=None)]
    maxw = 9.4 if landscape else 6.5
    if widths is None or len(widths) != len(hdr): widths = [maxw / len(hdr)] * len(hdr)
    if sum(widths) > maxw or landscape: widths = [w * maxw / sum(widths) for w in widths]
    doc.table(hdr, rows, caption=caption, label=label, col_widths=widths, font_size=size, align=["l"] + ["c"] * (len(hdr) - 1))

SUPP_METHODS = [
 ("Ablation variants", "Feature levels: A, exact allele; H, hierarchy ancestors (for point mutations, residue site and gene); K, class and subclass. "
  "LR-AH, LR-AK and LR-MR are logistic regressions on A + H, A + K and A + H + K without masking. LR-H is H + K only and LR-Honly is H only. "
  "Proposed-noH and Proposed-noK drop the H or K block from the masked model. Proposed-K1 uses a single, unmasked copy (K = 1) and is therefore "
  "algebraically identical to LR-MR; the two rows serve as an implementation check. Proposed-p0.1, -p0.5 and -p0.7 change the masking probability. GBT-MR is LightGBM on A + H + K."),
 ("Post-hoc baseline R1b", "R1b uses the same a-priori drug-to-mechanism table as R1 but keeps an eligible allele only if it is unseen in the training fold "
  "(class-level prior) or has a training positive predictive value ≥ 0.5. It was defined after the main results were inspected (deviation D3.2), is not part of the "
  "confirmatory family, and R1 results are reported exactly as pre-specified."),
 ("Regularisation sensitivity", "LR-A, LR-H and Proposed were re-run with C in {0.1, 0.3, 3, 10} on the splits of the main run (deviation D3.3). The headline configuration (C = 1) was not changed."),
 ("Mixed-effects model", "Pair-level differences in balanced accuracy were modelled with a species random intercept (statsmodels MixedLM); the interval is the 95% Wald interval for the intercept (deviation D3.4)."),
 ("Negative control, coverage and family recall", "Implemented in src/evaluation/review_checks.py (stages review and review_stats of run_all.py) and described in the main Methods; they were added after the main results had been inspected "
  "(deviation D3.7) and are exploratory. In the negative control a fixed random permutation (seed 12345) assigns each element the hierarchy and class annotation of another element that carries any."),
 ("Reproducing the results", "Run <i>python run_all.py --mode full</i> in the code package (restore the data snapshot first with <i>python scripts/restore_snapshot.py</i>); "
  "<i>--mode quick</i> runs a reduced configuration in about ten minutes. All table and figure files are regenerated by the same entry point."),
]

def build_supp(out):
    d = Doc(line_numbers=False, body_size=10.5, line_spacing=1.15)
    d.title("Supplementary material: " + MT.TITLE)
    d.h1("SUPPLEMENTARY METHODS")
    for h, t in SUPP_METHODS:
        d.h2(h); d.para(t, align="justify")
    d.h1("SUPPLEMENTARY TABLES")
    S = lambda n, f: TAB / f
    csv_table(d, TAB / "tableS_main_vme.csv", "Very major error rate (resistant isolates predicted susceptible; mean over pairs with species-clustered 95% interval).", "Table S1A", [1.3, 1.3, 1.3, 1.3, 1.3], size=8)
    csv_table(d, TAB / "tableS_main_me.csv", "Major error rate (susceptible isolates predicted resistant).", "Table S1B", [1.3, 1.3, 1.3, 1.3, 1.3], size=8)
    for f, nm, lab in (("mcc", "Matthews correlation coefficient", "S1C"), ("auroc", "Area under the ROC curve", "S1D"), ("auprc", "Area under the precision–recall curve", "S1E"),
                       ("f1_macro", "Macro-F1", "S1F"), ("brier", "Brier score", "S1G"), ("ece", "Expected calibration error (10 bins)", "S1H")):
        csv_table(d, TAB / f"tableS_main_{f}.csv", nm + " by regime.", "Table " + lab, [1.3, 1.3, 1.3, 1.3, 1.3], size=8)
    d.landscape_section()
    csv_table(d, TAB / "tableS_confirmatory_one_pair_per_class.csv", "Confirmatory comparisons restricted to one species–drug pair per species and drug class (sensitivity analysis).",
              "Table S2", [0.6, 1.2, 0.5, 0.7, 0.7, 1.0, 0.9, 0.9], size=8, landscape=True,
              rename={"Mean diff": "Mean diff.", "HL diff": "HL diff."})
    csv_table(d, TAB / "tableS_H3_equivalence.csv", "Equivalence of Proposed and LR-A on familiar data (two one-sided tests, margin ±0.02 balanced accuracy).", "Table S3A",
              [0.6, 0.4, 0.6, 0.6, 0.6, 0.6, 0.65, 0.65, 0.65, 0.55], size=7.5, landscape=True)
    csv_table(d, TAB / "tableS_H4_novelty_flag.csv", "Association between the unseen-element flag and error under temporal hold-out (Cochran–Mantel–Haenszel, stratified by pair).", "Table S3B",
              [0.65, 0.45, 0.55, 0.6, 0.55, 0.55, 0.5, 0.4, 0.4, 0.5, 0.4, 0.5], size=7, landscape=True)
    csv_table(d, TAB / "tableS_ablation_paired_vs_proposed.csv", "Paired comparison of each ablation variant with Proposed (difference = variant minus Proposed; BH-adjusted p).", "Table S4A",
              [0.7, 1.05, 0.35, 0.55, 0.55, 0.55, 0.55, 0.4, 0.4, 0.45, 0.6, 0.6][:12], size=7, landscape=True)
    csv_table(d, TAB / "tableS_C_sensitivity.csv", "Regularisation-strength sensitivity (exploratory).", "Table S4B",
              [0.55, 1.0, 0.35, 0.35, 0.5, 0.5, 0.5, 0.45, 0.45, 0.45, 0.35, 0.35, 0.35, 0.55][:14], size=6.5, landscape=True)
    R2 = json.load(open(RES / "review2_stats.json"))
    e1 = pd.DataFrame(R2["E1_means"]); e1 = e1[e1.metric == "ba"].copy()
    cmp1 = pd.DataFrame([r for r in R2["comparisons"] if r["experiment"] == "E1"])
    rows = [[r.split, r.model, f"{r.mean:.3f} ({r.lo:.3f}–{r.hi:.3f})", f"{e1x(R2, r.split, r.model, 'vme'):.3f}", f"{e1x(R2, r.split, r.model, 'me'):.3f}"] for r in e1.itertuples()]
    d.table(["Regime", "Model", "Balanced accuracy (95% CI)", "Very major error rate", "Major error rate"], rows,
            caption="Baselines tuned inside the training set (exploratory). Models with suffix -cv choose C (logistic regression, Proposed) or one of four LightGBM configurations by three-fold cross-validation on the training set only; other rows are the untuned models of the main analysis.",
            label="Table S4C", col_widths=[0.9, 1.1, 1.7, 1.2, 1.1], font_size=8)
    rows = [[r.split, f"{r.a} − {r.b}", str(r.n), f"{r.mean_diff:+.4f}", f"{r.hl:+.4f} ({r.hl_lo:+.4f} to {r.hl_hi:+.4f})", f"{r.wins}/{r.ties}/{r.losses}", f"{r.wilcoxon_p_bh:.2g}"] for r in cmp1.itertuples()]
    d.table(["Regime", "Comparison", "Pairs", "Mean diff.", "HL difference (95% CI)", "W/T/L", "p (BH)"], rows,
            caption="Paired comparisons for the tuned-baseline experiment (balanced accuracy; Hodges–Lehmann difference with species-clustered 95% bootstrap interval, 2,000 resamples; Benjamini–Hochberg adjustment over all exploratory comparisons of this experiment family).",
            label="Table S4D", col_widths=[0.8, 1.9, 0.5, 0.8, 1.7, 0.8, 0.6], font_size=7.5)
    csv_table(d, TAB / "table5_robustness.csv", "Robustness: mean balanced accuracy under perturbation (last column: unperturbed reference over the same pairs).", "Table S5",
              [1.1, 0.5, 0.9, 0.8, 0.5, 0.7, 0.7, 0.9], size=7.5, landscape=True,
              rename={"ba_mean": "BA mean", "ba_median": "BA median", "ba_unperturbed_all_pairs": "BA unperturbed", "n_pairs": "Pairs"})
    eb = json.load(open(RES / "efficiency_benchmark.json"))["models"]
    rows = [[m, f"{v['n_features']:,}", f"{v['n_params']:,}", f"{v['fit_s']:.3f}", f"{v['predict_ms_per_isolate']:.4f}", f"{v['extra_peak_mb']:.1f}"]
            for m, v in eb.items() if m != "LOAD"]
    d.table(["Model", "Features", "Parameters", "Fit time (s)", "Predict (ms/isolate)", "Extra peak memory (MB)"], rows,
            caption=f"Computational cost on one thread for a single 80/20 split of the E. coli–ampicillin pair ({eb['LR-A']['n_train']:,} training and {eb['LR-A']['n_test']:,} test isolates); fit time is the median of three fits and extra peak memory is the peak resident set size minus that of a process that only loaded the data. Energy was not measured.",
            label="Table S6A", col_widths=[1.2, 0.9, 1.0, 1.0, 1.2, 1.2], font_size=8.5)
    sc = pd.DataFrame(json.load(open(RES / "efficiency_benchmark.json"))["scaling"])
    d.table(["Model", "Training fraction", "Training isolates", "Fit time (s)", "Extra peak memory (MB)"],
            [[r.model, f"{r.fraction:g}", f"{int(r.n_train):,}", f"{r.fit_s:.3f}", f"{r.extra_peak_mb:.1f}"] for r in sc.itertuples()],
            caption="Fit time against training-set size (random subsets of the training split of the same pair; one thread; median of three fits).", label="Table S6B", col_widths=[1.2, 1.2, 1.3, 1.1, 1.3], font_size=8.5)
    csv_table(d, TAB / "tableS_leakage_audit.csv", "Leakage audit over all splits of each regime.", "Table S7", [1.0, 0.9, 1.5, 1.6, 1.5], size=8, landscape=True)
    csv_table(d, TAB / "tableS_error_taxonomy.csv", "Error taxonomy (mutually exclusive classes; shares of all errors and of all predictions).", "Table S8A", [0.8, 0.8, 2.6, 0.7, 0.8, 0.8], size=7.5, landscape=True)
    csv_table(d, TAB / "tableS_flag_triage.csv", "Use of the unseen-element flag for triage (workload = flagged share of calls; capture = share of errors that are flagged; lift = precision/base error rate).", "Table S8B",
              [0.5, 0.5, 0.55, 0.6, 0.55, 0.5, 0.55, 0.45, 0.65, 0.55, 0.5][:11], size=7, landscape=True, drop_rows=lambda x: x["level"] == "pooled")
    csv_table(d, TAB / "tableS_per_species_gain.csv", "Gain of Proposed over LR-A by species (balanced accuracy).", "Table S9", [1.1, 1.8, 0.7, 0.8, 0.8, 0.7, 0.7][:7], size=8, landscape=True)
    fam = pd.read_csv(RES / "family_recall.csv")
    fam["example_alleles"] = fam["example_alleles"].str.replace("=POINT", "", regex=False)
    for c in ("recall_Proposed", "recall_LR-A", "recall_GBT-A", "recall_R1"): fam[c] = (100 * fam[c]).round(0).astype(int)
    fam.to_csv(TAB / "tableS_family_recall.csv", index=False)
    csv_table(d, TAB / "tableS_family_recall.csv", "Recovery of withheld alleles by gene family under unseen-allele hold-out (all families; % of resistant carriers predicted resistant).", "Table S10",
              [1.2, 0.5, 0.7, 3.0, 0.6, 0.6, 0.6, 0.6], size=7, landscape=True, rename={"n_resistant_carrier_draws": "carrier draws", "n_pairs": "pairs"})
    RC = json.load(open(RES / "review_checks.json"))
    nc = pd.DataFrame(RC["negative_control"])[["split", "a", "b", "n", "mean_diff", "hl", "hl_lo", "hl_hi", "wins", "ties", "losses", "wilcoxon_p", "wilcoxon_p_bh"]]
    nc.to_csv(TAB / "tableS_negative_control.csv", index=False)
    csv_table(d, TAB / "tableS_negative_control.csv", "Negative control: paired comparisons with shuffled hierarchy annotations (difference = first minus second model; BH-adjusted p).", "Table S11",
              [0.8, 1.0, 1.0, 0.4, 0.7, 0.6, 0.6, 0.6, 0.4, 0.4, 0.4, 0.7, 0.7], size=7.5, landscape=True, rename={"a": "model A", "b": "model B"})
    cv = pd.read_csv(RES / "coverage_unseen_by_split.csv").groupby("split")[["n_test", "n_flagged", "n_occ", "occ_family_seen", "occ_anyH_seen", "occ_class_seen", "flagged_fully_covered_anyH_or_class"]].sum().reset_index()
    cv.to_csv(TAB / "tableS_coverage_unseen.csv", index=False)
    csv_table(d, TAB / "tableS_coverage_unseen.csv", "Coverage of unseen elements by the hierarchy: occurrences of elements absent from training in test isolates, and how many had their gene family or site, any hierarchy ancestor, or class annotation in training (summed over splits and pairs).", "Table S12",
              [0.8, 0.8, 0.8, 0.8, 0.9, 0.9, 0.9, 1.1], size=8, landscape=True)
    wt = pd.DataFrame(RC["isolate_weighted"]); wt.to_csv(TAB / "tableS_isolate_weighted.csv", index=False)
    csv_table(d, TAB / "tableS_isolate_weighted.csv", "Isolate-weighted sensitivity: mean paired difference in balanced accuracy (Proposed minus LR-A) weighted by test-set size, with species-clustered 95% bootstrap interval.", "Table S13",
              [0.8, 0.7, 1.0, 0.8, 0.8, 1.0], size=8, landscape=True, rename={"lo": "95% lo", "hi": "95% hi"})
    rf = pd.read_csv(RES / "r1_rule_elements_by_family.csv")
    rows = []
    for org_, g in rf.groupby("org"):
        tot = g.susceptible.sum(); g = g.sort_values("susceptible", ascending=False).head(5)
        for _, r in g.iterrows():
            rows.append(dict(org=org_.replace("_", " "), family=r.family, pairs=int(r.n_pairs), carrier_calls=int(r.carrier_calls), susceptible=int(r.susceptible),
                             ppv_pct=round(100 * r.ppv, 0), share_of_susceptible_calls_pct=round(100 * r.susceptible / tot, 0)))
    pd.DataFrame(rows).to_csv(TAB / "tableS_r1_false_positive_families.csv", index=False)
    csv_table(d, TAB / "tableS_r1_false_positive_families.csv", "Gene families behind the false resistance calls of the catalogue rule R1 (all isolates, no hold-out; top five families per species group). Carrier calls are isolate-drug calls in which the isolate carries an allele that satisfies the rule; ppv, share of carrier calls that were resistant; share, share of the susceptible carrier calls of the species group.", "Table S14",
              [1.5, 1.2, 0.6, 0.9, 0.9, 0.6, 1.2], size=8, landscape=True, rename={"ppv_pct": "ppv %", "share_of_susceptible_calls_pct": "share of susceptible calls %", "carrier_calls": "carrier calls"})
    jk = pd.DataFrame(RC["species_jackknife"]); jk = jk[["split", "left_out", "n_pairs", "n_species", "mean_diff", "hl", "hl_lo", "hl_hi", "wilcoxon_p"]]
    jk.to_csv(TAB / "tableS_species_jackknife.csv", index=False)
    csv_table(d, TAB / "tableS_species_jackknife.csv", "Leave-one-species-out sensitivity of the confirmatory comparisons against LR-A (Proposed minus LR-A, balanced accuracy; Hodges–Lehmann difference with species-clustered 95% bootstrap interval, 2,000 resamples; left_out = none is the full comparison).", "Table S15",
              [1.0, 1.7, 0.6, 0.7, 0.8, 0.7, 0.7, 0.7, 0.8], size=8, landscape=True, rename={"hl_lo": "HL lo", "hl_hi": "HL hi", "hl": "HL", "mean_diff": "mean diff", "wilcoxon_p": "Wilcoxon p"})
    import run_comparison
    RA, RC_, _k = run_comparison.compute()
    RA.to_csv(TAB / "tableS_run1_vs_run2_balanced_accuracy.csv", index=False); RC_.to_csv(TAB / "tableS_run1_vs_run2_confirmatory.csv", index=False)
    csv_table(d, TAB / "tableS_run1_vs_run2_balanced_accuracy.csv", "Run 1 (feature order depended on the Python hash seed; discarded) versus run 2 (deterministic; reported): mean balanced accuracy over species-drug pairs.", "Table S16A",
              [1.0, 1.0, 0.9, 0.9, 1.0, 1.1, 1.1], size=8, landscape=True)
    csv_table(d, TAB / "tableS_run1_vs_run2_confirmatory.csv", "Run 1 versus run 2: confirmatory comparisons (Hodges-Lehmann median paired difference in balanced accuracy with species-clustered 95% bootstrap interval; Holm-adjusted Wilcoxon p).", "Table S16B",
              [0.6, 0.8, 0.7, 0.7, 0.7, 0.8, 0.7, 0.7, 0.7, 0.8], size=7.5, landscape=True)
    e2 = pd.DataFrame(R2["E2_means"]); recd = {r["model"]: r["carrier_recall"] for r in R2["E2_carrier_recall"]}
    rows = []
    for m in ["R1", "LR-A", "GBT-A", "LR-H", "GBT-MR", "Proposed"]:
        g = e2[e2.model == m].set_index("metric")["mean"]; ci = e2[(e2.model == m) & (e2.metric == "ba")].iloc[0]
        rows.append([m, f"{ci['mean']:.3f} ({ci['lo']:.3f}–{ci['hi']:.3f})", f"{g['vme']:.3f}", f"{g['me']:.3f}", f"{100 * recd[m]:.0f}"])
    d.table(["Model", "Balanced accuracy (95% CI)", "Very major error rate", "Major error rate", "Recall of resistant carriers (%)"], rows,
            caption=f"Whole-family hold-out (exploratory): every allele of the withheld gene families or residue sites is absent from training. {R2['E2_design']['n_pairs']} pairs, {R2['E2_design']['n_draws']} draws; recall is pooled over carrier draws.",
            label="Table S17A", col_widths=[1.0, 1.8, 1.2, 1.1, 1.4], font_size=8)
    cmp2 = pd.DataFrame([r for r in R2["comparisons"] if r["experiment"] == "E2"])
    rows = [[("Gain over LR-A: whole-family minus single-allele hold-out" if r.a == "gain_NOVELFAM" else f"{r.a} − {r.b}"), str(r.n), f"{r.mean_diff:+.4f}", f"{r.hl:+.4f} ({r.hl_lo:+.4f} to {r.hl_hi:+.4f})", f"{r.wins}/{r.ties}/{r.losses}", f"{r.wilcoxon_p_bh:.2g}"] for r in cmp2.itertuples()]
    d.table(["Comparison", "Pairs", "Mean diff.", "HL difference (95% CI)", "W/T/L", "p (BH)"], rows,
            caption="Paired comparisons in the whole-family hold-out (balanced accuracy; the last row compares the gain of Proposed over LR-A in this design with its gain in the allele-level design on the same pairs).",
            label="Table S17B", col_widths=[2.6, 0.5, 0.8, 1.9, 0.8, 0.6], font_size=7.5)
    e3 = pd.DataFrame(R2["E3_dose_response"])
    d.table(["Regime", "Coverage measure", "Pairs", "Mean share of unseen occurrences (%)", "Spearman ρ with gain", "p (unadjusted)"],
            [[r.split, r.coverage.replace("_", " "), str(r.n_pairs), f"{100 * r.mean_share:.0f}", f"{r.spearman_rho:+.2f}", f"{r.p_unadjusted:.3f}"] for r in e3.itertuples()],
            caption="Dose–response (post hoc, descriptive): pair-level Spearman correlation between the gain of Proposed over LR-A and the share of unseen-element occurrences whose family or site, any hierarchy ancestor, or class had been seen in training. Pairs of a species share isolates, so p-values are anti-conservative.",
            label="Table S17C", col_widths=[0.8, 1.3, 0.5, 1.6, 1.2, 1.0], font_size=8)
    # ---- deployment safeguards (E4-E6; DEVIATIONS.md D7)
    R3 = _r3(); REG = {"NOVEL": "Unseen allele", "TEMPORAL": "Temporal"}
    RULE = {"NONE": "No abstention", "RAND": "Random", "LEVEL": "Novelty level", "LEVEL_REL": "Novelty level (drug-relevant alleles)", "CONF": "Confidence",
            "COMB_l0.25": "Confidence + 0.25 × level", "COMB_l0.5": "Confidence + 0.5 × level (primary)", "COMB_l1": "Confidence + 1 × level", "COMB_l2": "Confidence + 2 × level",
            "COMB_REL": "Confidence + 0.5 × level (drug-relevant)"}
    ci_ = lambda r: f"{r['mean']:.3f} ({r['lo']:.3f}–{r['hi']:.3f})"
    lv = pd.DataFrame(R3["E4_error_by_level"])
    rows = [[REG[r.split], r.model, str(r.level), f"{r.n:,}", f"{100 * r.share:.1f}", f"{100 * r.error:.1f}", f"{100 * r.vme_rate:.1f}", f"{100 * r.me_rate:.1f}"] for r in lv.sort_values(["split", "model", "level"]).itertuples()]
    pd.DataFrame(rows, columns=["regime", "model", "novelty_level", "calls", "share_of_calls_pct", "error_pct", "very_major_error_rate_pct", "major_error_rate_pct"]).to_csv(TAB / "tableS_E4_error_by_level.csv", index=False)
    d.table(["Regime", "Model", "Level", "Test calls", "Share of calls (%)", "Error rate (%)", "Very major error rate (%)", "Major error rate (%)"], rows,
            caption="Error by novelty level (exploratory; calls pooled over all pairs and test splits of the first model seed). Level 0, the isolate carries no allele-level element absent from training; level 1, at least one such element whose gene family or site was seen in training; level 2, at least one such element whose most specific hierarchy node was also unseen or absent. Very major error rate, share of resistant calls predicted susceptible; major error rate, share of susceptible calls predicted resistant.",
            label="Table S18A", col_widths=[1.0, 0.8, 0.5, 0.9, 1.0, 0.9, 1.3, 1.2], font_size=7.5)
    sm = pd.DataFrame(R3["E4_selective_means"]); sm["cov"] = (100 * sm.coverage).round().astype(int)
    rows, csvr = [], []
    for sp_ in ("NOVEL", "TEMPORAL"):
        for m in ("Proposed", "LR-A", "GBT-A"):
            for rule in ("NONE", "RAND", "LEVEL", "LEVEL_REL", "CONF", "COMB_l0.25", "COMB_l0.5", "COMB_l1", "COMB_l2", "COMB_REL"):
                g = sm[(sm.split == sp_) & (sm.model == m) & (sm.rule == rule)]
                c90 = 100 if rule == "NONE" else 90
                b90 = g[(g["cov"] == c90) & (g.metric == "ber")]
                if b90.empty: continue
                cap = lambda met, c: (f"{100 * g[(g['cov'] == c) & (g.metric == met)].iloc[0]['mean']:.0f}" if not g[(g['cov'] == c) & (g.metric == met)].empty and rule != "NONE" else "–")
                b80 = g[(g["cov"] == 80) & (g.metric == "ber")]
                row = [REG[sp_], m, RULE[rule], ci_(b90.iloc[0]), cap("cap_err", 90), cap("cap_vme", 90), (f"{b80.iloc[0]['mean']:.3f}" if not b80.empty else "–"), str(int(b90.iloc[0]["n"]))]
                rows.append(row)
    pd.DataFrame(rows, columns=["regime", "model", "rule", "balanced_error_90pct_coverage_ci", "errors_captured_pct", "very_major_errors_captured_pct", "balanced_error_80pct_coverage", "pairs"]).to_csv(TAB / "tableS_E4_selective_prediction.csv", index=False)
    d.table(["Regime", "Model", "Abstention rule", "Balanced error, 10% withheld (95% CI)", "Errors in withheld set (%)", "Very major errors in withheld set (%)", "Balanced error, 20% withheld", "Pairs"], rows,
            caption="Selective prediction (exploratory): balanced error of the retained calls after withholding the 10% (and 20%) of calls of each pair-split with the highest uncertainty score. Confidence = 1 − |2p − 1|; level = novelty level 0–2; the combined score adds λ × level to the confidence score (λ = 0.5 was the pre-specified primary rule; 0.25, 1 and 2 are sensitivity analyses); 'drug-relevant' rules count only unseen core elements that carry a drug-table subclass. Random abstention is the mean of 20 draws. Mean over pairs; the interval is a species-clustered 95% bootstrap interval.",
            label="Table S18B", col_widths=[0.8, 0.7, 2.0, 1.5, 0.9, 1.0, 0.9, 0.5], font_size=7)
    cm = [r for r in R3["comparisons"] if r["experiment"] == "E4" and (r.get("coverage") in (None, 0.9))]
    def cname(r):
        if r.get("model") is None: return f"Error: {r['a'].replace('level', 'level ')} − {r['b'].replace('level', 'level ')} (Proposed)"
        if r["b"] == "NONE": return f"{RULE[r['a']]} − no abstention"
        return f"{RULE[r['a']]} − confidence"
    rows = [[REG[r["split"]], r.get("model") or "Proposed", cname(r), str(r["n"]), f"{r['hl']:+.4f} ({r['hl_lo']:+.4f} to {r['hl_hi']:+.4f})", f"{r['wins']}/{r['ties']}/{r['losses']}",
             (f"{r['wilcoxon_p_holm']:.2g} (Holm)" if r.get("primary") else f"{r['wilcoxon_p_bh']:.2g}")] for r in cm]
    pd.DataFrame(rows, columns=["regime", "model", "comparison", "pairs", "hl_difference_ci", "wins_ties_losses", "p"]).to_csv(TAB / "tableS_E4_comparisons.csv", index=False)
    d.table(["Regime", "Model", "Comparison", "Pairs", "HL difference (95% CI)", "W/T/L", "p"], rows,
            caption="Paired comparisons for abstention (balanced error of retained calls, 10% withheld; a positive difference means the first rule leaves more error). HL, Hodges–Lehmann median paired difference with species-clustered 95% bootstrap interval; W/T/L, pairs in which the first rule left more, equal or less error (for error-by-level rows, more, equal or less error at the higher level). The primary contrasts carry a Holm-adjusted p (family of two); all other p-values are Benjamini–Hochberg-adjusted over the exploratory comparisons of E4.",
            label="Table S18C", col_widths=[0.8, 0.7, 2.5, 0.5, 1.8, 0.9, 0.9], font_size=7)
    e5m = pd.DataFrame(R3["E5_means"]); DES = {"RAND": "Random 25% of training", "SIM": "Shift-simulating", "LAST": "Most recent 25% of training"}
    rows = []
    for sp_ in ("NOVEL", "TEMPORAL"):
        for m in ("LR-A", "Proposed"):
            for des in ("RAND", "SIM", "LAST"):
                for var in ("mondrian", "marginal"):
                    g = e5m[(e5m.split == sp_) & (e5m.model == m) & (e5m.design == des) & (e5m.variant == var)].set_index("metric")
                    if g.empty: continue
                    f3 = lambda mt: (f"{g.loc[mt, 'mean']:.3f}" if mt in g.index else "–")
                    sub_ = f3("cov_R_car") if sp_ == "NOVEL" else f3("cov_R_flag")
                    sh = g.loc["cov_R", "share_ge_085"] if "cov_R" in g.index and g.loc["cov_R", "share_ge_085"] is not None else None
                    rows.append([REG[sp_], m, DES[des], "class-conditional" if var == "mondrian" else "marginal", str(int(g.loc["cov_R", "n"])),
                                 f"{g.loc['cov_R', 'mean']:.3f} ({g.loc['cov_R', 'lo']:.3f}–{g.loc['cov_R', 'hi']:.3f})", f3("cov_S"), f3("size"), f3("p_single"), f3("p_empty"), sub_,
                                 (f"{100 * sh:.0f}" if sh is not None else "–")])
    pd.DataFrame(rows, columns=["regime", "model", "calibration", "variant", "pair_splits_pairs", "coverage_resistant_ci", "coverage_susceptible", "mean_set_size", "singleton_share", "empty_share", "coverage_resistant_carriers_or_flagged", "pairs_cov_R_ge_0.85_pct"]).to_csv(TAB / "tableS_E5_conformal.csv", index=False)
    d.table(["Regime", "Model", "Calibration", "Variant", "Pairs", "Coverage, resistant (95% CI)", "Coverage, susceptible", "Set size", "Singleton share", "Empty share", "Coverage, carriers / flagged", "Pairs with R coverage ≥ 0.85 (%)"], rows,
            caption=f"Split-conformal prediction sets at nominal 90% coverage (exploratory), mean over the species–drug pairs that have a shift-simulating calibration set (unseen allele: {R3['E5_design']['n_pair_splits_matched']['NOVEL']} of {R3['E5_design']['n_pair_splits']['NOVEL']} pair-splits; temporal: {R3['E5_design']['n_pair_splits_matched']['TEMPORAL']} of {R3['E5_design']['n_pair_splits']['TEMPORAL']}). The class-conditional (Mondrian) variant calibrates a separate threshold for each phenotype class; the marginal variant uses one. Set size is the mean number of classes in the prediction set; a set of size zero contains no class. The coverage column on the right is for resistant carriers of withheld alleles (unseen-allele hold-out) or, under temporal hold-out, resistant isolates carrying an unseen element (flagged).",
            label="Table S19A", col_widths=[0.7, 0.65, 1.3, 0.9, 0.4, 1.25, 0.65, 0.45, 0.6, 0.5, 0.65, 0.7], font_size=6.5)
    cm = [r for r in R3["comparisons"] if r["experiment"] == "E5"]
    def c5(r):
        if r["a"] == "Proposed": return f"{r['metric']}: Proposed − LR-A ({r['design']} calibration)"
        if r["a"] == "mondrian": return f"{r['metric']}: class-conditional − marginal (random calibration, {r['model']})"
        return f"{r['metric']}: {r['a']} − {r['b']} ({r['model']})"
    rows = [[REG[r["split"]], c5(r), str(r["n"]), f"{r['hl']:+.4f} ({r['hl_lo']:+.4f} to {r['hl_hi']:+.4f})", f"{r['wins']}/{r['ties']}/{r['losses']}",
             (f"{r['wilcoxon_p_holm']:.2g} (Holm)" if r.get("primary") else f"{r['wilcoxon_p_bh']:.2g}")] for r in cm]
    pd.DataFrame(rows, columns=["regime", "comparison", "pairs", "hl_difference_ci", "wins_ties_losses", "p"]).to_csv(TAB / "tableS_E5_comparisons.csv", index=False)
    d.table(["Regime", "Comparison", "Pairs", "HL difference (95% CI)", "W/T/L", "p"], rows,
            caption="Paired comparisons for conformal prediction (exploratory; Hodges–Lehmann difference with species-clustered 95% bootstrap interval). cov_R, coverage of resistant isolates; cov_S, of susceptible isolates; size, mean set size; cov_R_car, coverage of resistant carriers of withheld alleles; cov_R_flag, of resistant isolates carrying an unseen element. The two primary contrasts (Proposed) carry a Holm-adjusted p (family of two); the rest are Benjamini–Hochberg-adjusted.",
            label="Table S19B", col_widths=[0.8, 3.0, 0.5, 1.8, 0.8, 0.8], font_size=7)
    e6m = pd.DataFrame(R3["E6_means"]); rows = []
    for m in ("R1", "LR-A", "GBT-A", "Proposed"):
        for k in (0, 1, 3, 10):
            g = e6m[(e6m.model == m) & (e6m.k == k)].set_index("metric")
            rows.append([m, str(k), f"{g.loc['ba', 'mean']:.3f} ({g.loc['ba', 'lo']:.3f}–{g.loc['ba', 'hi']:.3f})", f"{100 * g.loc['car_recall', 'mean']:.1f}", f"{100 * g.loc['vme', 'mean']:.1f}", f"{100 * g.loc['me', 'mean']:.1f}"])
    pd.DataFrame(rows, columns=["model", "k", "balanced_accuracy_ci", "carrier_recall_pct", "very_major_error_rate_pct", "major_error_rate_pct"]).to_csv(TAB / "tableS_E6_adaptation.csv", index=False)
    d6 = R3["E6_design"]
    d.table(["Model", "Labelled carriers added (k)", "Balanced accuracy (95% CI)", "Recall of resistant carriers (%)", "Very major error rate (%)", "Major error rate (%)"], rows,
            caption=f"Adaptation with a few labelled carriers (exploratory): {d6['n_pairs']} pairs with at least 15 carriers of the withheld alleles, {d6['n_draws']:,} draws, mean {d6['mean_carriers']:.0f} carriers per draw. Ten carriers were reserved per draw; the test set is the original test set minus the reserved carriers, and k of the reserved carriers were added to the training set. R1 uses no training data and is shown as a fixed reference. Carrier recall is the share of resistant carriers of the withheld alleles in the test set that were predicted resistant; all columns are means over pairs of the mean over draws.",
            label="Table S20A", col_widths=[0.9, 1.0, 1.8, 1.5, 1.1, 1.0], font_size=7.5)
    cm = [r for r in R3["comparisons"] if r["experiment"] == "E6"]
    rows = [[(f"Gain of Proposed over LR-A: k = 0 minus k = 10 (primary)" if r.get("primary") else f"BA: {r['a']} − {r['b']} at k = {r['k']}"), str(r["n"]), f"{r['mean_diff']:+.4f}",
             f"{r['hl']:+.4f} ({r['hl_lo']:+.4f} to {r['hl_hi']:+.4f})", f"{r['wins']}/{r['ties']}/{r['losses']}", (f"{r['wilcoxon_p_holm']:.2g} (Holm)" if r.get("primary") else f"{r['wilcoxon_p_bh']:.2g}")] for r in cm]
    pd.DataFrame(rows, columns=["comparison", "pairs", "mean_diff", "hl_difference_ci", "wins_ties_losses", "p"]).to_csv(TAB / "tableS_E6_comparisons.csv", index=False)
    d.table(["Comparison", "Pairs", "Mean diff.", "HL difference (95% CI)", "W/T/L", "p"], rows,
            caption="Paired comparisons for the adaptation experiment (balanced accuracy; Hodges–Lehmann difference with species-clustered 95% bootstrap interval). The primary contrast compares the gain of Proposed over LR-A when no carrier is added with the gain when ten are added; it is the only primary test of E6, so Holm adjustment leaves its Wilcoxon p-value unchanged; the other p-values are Benjamini–Hochberg-adjusted.",
            label="Table S20B", col_widths=[3.0, 0.5, 0.8, 1.9, 0.8, 0.9], font_size=7.5)
    pd.DataFrame(R3["comparisons"]).to_csv(TAB / "tableS_E4_E6_all_comparisons.csv", index=False)
    d.portrait_section()
    d.h1("SUPPLEMENTARY FIGURES")
    d.figure(FIG / "fig5_robustness.png", "Robustness of balanced accuracy to label noise, element dropout, training-set size and minority down-sampling under cluster-disjoint and temporal splits.", label="Fig. S1")
    d.figure(FIG / "fig7_bioproject_and_cross_species.png", "Exploratory shifts: leave-one-bioproject-out and leave-one-species-out.", label="Fig. S2")
    d.para("The full per-pair results (all models and regimes), robustness results in long format and the raw per-split results are provided as CSV files in the tables/ and results/ folders of the submission package.", size=10)
    d.save(out)

def main():
    if "--pdf-variant" in sys.argv:       # same manuscript with text-typeset equations, for PDF conversion where LibreOffice Math is not installed
        dest = pathlib.Path(sys.argv[sys.argv.index("--pdf-variant") + 1]); dest.mkdir(parents=True, exist_ok=True); EQUATIONS.clear()
        build_main(dest / "Final_Manuscript.docx"); print("wrote PDF-variant DOCX (text equations) to", dest); return
    out = TJS / "manuscript"; out.mkdir(exist_ok=True)
    wc_ab, wc_im = build_main(out / "Final_Manuscript.docx")
    build_supp(TJS / "supplementary" / "Supplementary_Material.docx")
    pd.DataFrame(CLAIMS).to_csv(out / "claim_evidence_map.csv", index=False)
    json.dump({"abstract_words": wc_ab, "importance_words": wc_im, "n_citations": len(CITE_ORDER), "cite_order": CITE_ORDER, "n_numeric_claims": len(CLAIMS),
               "unused_verified_refs": sorted((set(REFJ["doi"]) | set(REFJ["no_doi_openalex_confirmed"])) - set(CITE_ORDER))},
              open(out / "build_report.json", "w"), indent=1)
    print("abstract words", wc_ab, "| importance words", wc_im, "| citations", len(CITE_ORDER), "| numeric claims", len(CLAIMS))
    if MISSING:
        print("MISSING KEYS:", sorted(MISSING)); sys.exit(1)

if __name__ == "__main__":
    main()
