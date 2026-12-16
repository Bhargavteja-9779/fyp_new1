#!/usr/bin/env python3
"""Phase 22 helper: test every hand-written QUALITATIVE statement of the manuscript against the machine-generated result files.

Numbers in the manuscript are templated from result files (collect_numbers.py).  Words such as "all six", "no better than", "lowest",
"at least as accurate in every setting", "indistinguishable" are typed by hand, so they can go stale when a run changes.  Each claim below
quotes the manuscript wording, evaluates a Boolean on the result files and prints PASS/FAIL with the evidence.  Exit status 1 on any FAIL.
Run:  python REVIEW/evidence/qualitative_claims_check.py
"""
import json, pathlib, sys
import pandas as pd, numpy as np

TJS = pathlib.Path(__file__).resolve().parents[2]; R = TJS / "results"
S = json.load(open(R / "statistics.json")); RC = json.load(open(R / "review_checks.json"))
summ = pd.read_csv(R / "summary_by_split_model.csv"); rob = pd.read_csv(R / "robustness_summary.csv")
E = json.load(open(R / "error_analysis.json"))

def m(metric, model, split):
    r = summ[(summ.metric == metric) & (summ.model == model) & (summ.split == split)]
    return float(r["mean"].iloc[0])

out = []
def claim(cid, text, ok, ev):
    out.append((cid, text, bool(ok), ev)); print(("PASS" if ok else "FAIL"), cid, "|", text, "|", ev)

conf = {(r["split"], r["comparator"]): r for r in S["confirmatory"]}
# ---- confirmatory family
claim("Q01", "Both pre-specified hypotheses supported against all three comparators after Holm correction",
      all(r["wilcoxon_p_holm"] < 0.05 and r["hl_lo"] > 0 for r in conf.values()),
      "; ".join(f"{k[0]}/{k[1]} holm={r['wilcoxon_p_holm']:.1e} HLlo={r['hl_lo']:+.4f}" for k, r in conf.items()))
mx = {(r["split"], r["comparator"]): r for r in S["mixed_effects_sensitivity"]}
claim("Q02", "mixed model: all six intervals excluding zero", len(mx) >= 6 and all(r["lo"] > 0 for r in mx.values()), f"n={len(mx)} min lo={min(r['lo'] for r in mx.values()):+.4f}")
op = {(r["split"], r["comparator"]): r for r in S["confirmatory_one_pair_per_class"]}
t = op[("TEMPORAL", "LR-A")]
claim("Q03", "one-pair-per-class temporal interval vs LR-A reaches zero (lower limit <= ~0)", t["hl_lo"] <= 5e-5, f"lo={t['hl_lo']:+.2e}")
claim("Q03b", "one-pair-per-class unseen-allele interval vs LR-A excludes zero", op[("NOVEL", "LR-A")]["hl_lo"] > 0, f"lo={op[('NOVEL','LR-A')]['hl_lo']:+.4f}")
claim("Q03c", "one-pair-per-class unseen-allele interval vs R1 reaches zero", op[("NOVEL", "R1")]["hl_lo"] <= 0, f"lo={op[('NOVEL','R1')]['hl_lo']:+.4f}")
jk = pd.DataFrame(RC["species_jackknife"]); jk = jk[jk.left_out != "none"]
for sp in ["NOVEL", "TEMPORAL"]:
    rows = jk[jk.split == sp]
    claim(f"Q04-{sp}", f"jackknife {sp}: every leave-one-species-out interval excludes zero", len(rows) == 8 and bool((rows.hl_lo > 0).all()), f"n={len(rows)} min lo={rows.hl_lo.min():+.4f}")

# ---- accuracy loss under shift
for mod in ["LR-A", "GBT-A", "RF-A", "MLP-A"]:
    ba = [m("ba", mod, s) for s in ["RAND", "GROUP", "TEMPORAL", "NOVEL"]]
    claim(f"Q05-{mod}", f"{mod}: balanced accuracy falls monotonically RAND > GROUP > TEMPORAL > NOVEL", all(a > b for a, b in zip(ba, ba[1:])), " > ".join(f"{x:.3f}" for x in ba))
claim("Q06", "GBT-A, RF-A, MLP-A were no better than LR-A in any regime (mean BA)",
      all(m("ba", mod, s) <= m("ba", "LR-A", s) + 1e-9 for mod in ["GBT-A", "RF-A", "MLP-A"] for s in ["RAND", "GROUP", "TEMPORAL", "NOVEL"]),
      "; ".join(f"{mod}-{s}:{m('ba', mod, s) - m('ba', 'LR-A', s):+.4f}" for mod in ["GBT-A", "RF-A", "MLP-A"] for s in ["RAND", "GROUP", "TEMPORAL", "NOVEL"]))
claim("Q07", "loss under unseen-allele hold-out is mostly missed resistance: VME rises, ME stays flat (LR-A)",
      m("vme", "LR-A", "NOVEL") - m("vme", "LR-A", "RAND") > 0.1 and abs(m("me", "LR-A", "NOVEL") - m("me", "LR-A", "RAND")) < 0.03,
      f"VME {m('vme','LR-A','RAND'):.3f}->{m('vme','LR-A','NOVEL'):.3f}; ME {m('me','LR-A','RAND'):.3f}->{m('me','LR-A','NOVEL'):.3f}")
# ---- hierarchy-only vs full
claim("Q08", "LR-H (no allele features) as accurate as Proposed under shift (|diff|<=0.002 BA)",
      all(abs(m("ba", "LR-H", s) - m("ba", "Proposed", s)) <= 0.002 for s in ["TEMPORAL", "NOVEL"]),
      "; ".join(f"{s}: LR-H {m('ba','LR-H',s):.4f} vs Proposed {m('ba','Proposed',s):.4f}" for s in ["TEMPORAL", "NOVEL"]))
claim("Q09", "LR-H slightly less accurate than Proposed under random and cluster-disjoint splits",
      all(m("ba", "LR-H", s) < m("ba", "Proposed", s) for s in ["RAND", "GROUP"]), "; ".join(f"{s}: {m('ba','LR-H',s):.4f} < {m('ba','Proposed',s):.4f}" for s in ["RAND", "GROUP"]))
claim("Q10", "masking probabilities 0.1-0.7 indistinguishable (range of BA <= 0.003 in each regime)",
      all(np.ptp([m("ba", f"Proposed-p{p}", s) for p in ["0.1", "0.5", "0.7"]] + [m("ba", "Proposed", s)]) <= 0.003 for s in ["GROUP", "TEMPORAL", "NOVEL"]),
      "; ".join(f"{s}: range {np.ptp([m('ba', f'Proposed-p{p}', s) for p in ['0.1','0.5','0.7']] + [m('ba','Proposed',s)]):.4f}" for s in ["GROUP", "TEMPORAL", "NOVEL"]))
claim("Q11", "GBT on all levels (GBT-MR) improves on GBT-A under unseen-allele hold-out",
      m("ba", "GBT-MR", "NOVEL") > m("ba", "GBT-A", "NOVEL") + 0.03, f"{m('ba','GBT-MR','NOVEL'):.3f} vs {m('ba','GBT-A','NOVEL'):.3f}")
ab = {(r["split"], r["model"], r["ref"]): r for r in S["ablation"]}
nh = ab.get(("NOVEL", "Proposed-noH", "Proposed")); nk = ab.get(("NOVEL", "Proposed-noK", "Proposed"))
if nh and nk:
    claim("Q12", "removing hierarchy reduces BA more than removing class under unseen-allele hold-out; class CI includes zero",
          nh["hl"] < nk["hl"] < 0 + 1e-12 and nk["hl_lo"] < 0 < nk["hl_hi"], f"noH {nh['hl']:+.4f} [{nh['hl_lo']:+.4f},{nh['hl_hi']:+.4f}]; noK {nk['hl']:+.4f} [{nk['hl_lo']:+.4f},{nk['hl_hi']:+.4f}]")
else:
    claim("Q12", "removing hierarchy vs class (ablation rows present)", False, f"keys present: {sorted({(k[1], k[2]) for k in ab})[:8]}")
# ---- negative control
nc = {(r["split"], r["a"], r["b"]): r for r in RC["negative_control"]}
x = nc[("NOVEL", "Proposed-shuf", "LR-A")]; y = nc[("NOVEL", "Proposed", "Proposed-shuf")]
claim("Q13", "unseen-allele: shuffled-annotation Proposed no better than LR-A (CI includes zero) and well below Proposed (CI excludes zero)",
      x["hl_lo"] < 0 < x["hl_hi"] and y["hl_lo"] > 0, f"shuf-LR-A {x['hl']:+.4f} [{x['hl_lo']:+.4f},{x['hl_hi']:+.4f}]; Proposed-shuf {y['hl']:+.4f} [{y['hl_lo']:+.4f},{y['hl_hi']:+.4f}]")
x2 = nc[("TEMPORAL", "Proposed-shuf", "LR-A")]; y2 = nc[("TEMPORAL", "Proposed", "Proposed-shuf")]
claim("Q13b", "temporal: shuffled model not better than LR-A (CI includes zero); Proposed better than shuffled (CI excludes zero)",
      x2["hl_lo"] < 0 < x2["hl_hi"] and y2["hl_lo"] > 0, f"shuf-LR-A {x2['hl']:+.4f} [{x2['hl_lo']:+.4f},{x2['hl_hi']:+.4f}]; Proposed-shuf {y2['hl']:+.4f} [{y2['hl_lo']:+.4f},{y2['hl_hi']:+.4f}]")
x3 = nc.get(("GROUP", "Proposed-shuf", "LR-A"))
claim("Q13c", "cluster-disjoint: shuffled annotations slightly hurt relative to LR-A (CI excludes zero, negative)", bool(x3 and x3["hl_hi"] < 0), f"{x3['hl']:+.4f} [{x3['hl_lo']:+.4f},{x3['hl_hi']:+.4f}]" if x3 else "missing")

# ---- R1 / catalogue rule
claim("Q14", "R1 has the lowest VME of any model under unseen-allele hold-out",
      m("vme", "R1", "NOVEL") <= min(m("vme", mm, "NOVEL") for mm in summ.model.unique() if mm not in ("R1",) and not mm.startswith("R1")), f"R1 {m('vme','R1','NOVEL'):.3f}; min other {min(m('vme', mm, 'NOVEL') for mm in summ.model.unique() if not mm.startswith('R1')):.3f}")
claim("Q15", "R1 major error rate far above Proposed under unseen-allele hold-out (>2x)", m("me", "R1", "NOVEL") > 2 * m("me", "Proposed", "NOVEL"), f"{m('me','R1','NOVEL'):.3f} vs {m('me','Proposed','NOVEL'):.3f}")
claim("Q16", "R1b narrowed but did not close the gap to Proposed (R1 < R1b < Proposed, BA unseen-allele)", m("ba", "R1", "NOVEL") < m("ba", "R1b", "NOVEL") < m("ba", "Proposed", "NOVEL"), f"{m('ba','R1','NOVEL'):.3f} < {m('ba','R1b','NOVEL'):.3f} < {m('ba','Proposed','NOVEL'):.3f}")
claim("Q17", "R2 much weaker than R1 (BA at least 0.1 lower)", m("ba", "R1", "NOVEL") - m("ba", "R2", "NOVEL") > 0.1, f"{m('ba','R1','NOVEL'):.3f} vs {m('ba','R2','NOVEL'):.3f}")
claim("Q17b", "Proposed VME is between LR-A and R1 under unseen-allele hold-out", m("vme", "R1", "NOVEL") < m("vme", "Proposed", "NOVEL") < m("vme", "LR-A", "NOVEL"), f"{m('vme','R1','NOVEL'):.3f} < {m('vme','Proposed','NOVEL'):.3f} < {m('vme','LR-A','NOVEL'):.3f}")

# ---- robustness
need = ["ba_Proposed", "ba_LR-A"]
pert = rob[~rob.experiment.isin(["bioproject", "loso"])]
claim("Q18", "Proposed at least as accurate as LR-A in every perturbation setting", bool((pert["ba_Proposed"] >= pert["ba_LR-A"] - 1e-12).all()), f"min diff {(pert['ba_Proposed'] - pert['ba_LR-A']).min():+.4f} over {len(pert)} settings")
ed = pert[(pert.experiment == "element_dropout") & (pert.level.astype(str) == "0.3")]; assert len(ed) == 2, "expected GROUP and TEMPORAL rows"
claim("Q19", "removing 30% of elements cost all learned models about 0.06-0.12 BA", len(ed) == 2 and bool(((-ed[["delta_vs_unperturbed_LR-A", "delta_vs_unperturbed_GBT-A", "delta_vs_unperturbed_Proposed"]]).stack().between(0.06, 0.12)).all()), ed[["split", "delta_vs_unperturbed_LR-A", "delta_vs_unperturbed_GBT-A", "delta_vs_unperturbed_Proposed"]].round(3).to_dict("records").__str__())
bp = rob[rob.experiment == "bioproject"].iloc[0]; lo = rob[rob.experiment == "loso"].iloc[0]
claim("Q20", "bioproject hold-out: Proposed > LR-A > R1", bp["ba_Proposed"] > bp["ba_LR-A"] > bp["ba_R1"], f"{bp['ba_Proposed']:.3f} > {bp['ba_LR-A']:.3f} > {bp['ba_R1']:.3f}")
claim("Q21", "LOSO: R1 > Proposed > LR-A and Proposed vs R1 not significant (BH p > 0.05)", lo["ba_R1"] > lo["ba_Proposed"] > lo["ba_LR-A"] and lo["p_bh_vs_R1"] > 0.05, f"R1 {lo['ba_R1']:.3f} Proposed {lo['ba_Proposed']:.3f} LR-A {lo['ba_LR-A']:.3f}; p_bh_vs_R1={lo['p_bh_vs_R1']:.3f}")

# ---- per species / class
ps = pd.DataFrame(S["per_species_gain_vs_LR-A"])
g = ps[ps.split == "NOVEL"].set_index("org").mean_gain; gt = ps[ps.split == "TEMPORAL"].set_index("org").mean_gain
claim("Q22", "unseen-allele gain largest for Salmonella, S. aureus, E. coli/Shigella (top 3 of 8)", set(g.nlargest(3).index) == {"Salmonella", "Staphylococcus_aureus", "Escherichia_coli_Shigella"}, str(g.round(3).sort_values(ascending=False).to_dict()))
big = ps[(ps.split == "NOVEL") & (ps.n_pairs >= 5)].set_index("org").mean_gain
claim("Q23", "among species with >=5 pairs, smallest gains are Acinetobacter, Klebsiella, P. aeruginosa", set(big.nsmallest(3).index) == {"Acinetobacter", "Klebsiella", "Pseudomonas_aeruginosa"}, str(big.round(3).sort_values().to_dict()))
claim("Q24", "Campylobacter and N. gonorrhoeae rest on <=2 and 1 NOVEL pairs", int(ps[(ps.split == "NOVEL") & (ps.org == "Campylobacter")].n_pairs.iloc[0]) <= 2 and int(ps[(ps.split == "NOVEL") & (ps.org == "Neisseria_gonorrhoeae")].n_pairs.iloc[0]) == 1, "n_pairs from statistics.json")
gc = {r["drug_class"]: r for r in E["gain_by_class"]["NOVEL"]}
claim("Q25", "macrolide, lincosamide, phenicol gains are the largest by class and rest on <=2 pairs each", all(gc[c]["count"] <= 2 for c in ["macrolide", "lincosamide", "phenicol"]) and min(gc[c]["mean"] for c in ["macrolide", "lincosamide", "phenicol"]) > max(v["mean"] for k, v in gc.items() if k not in ("macrolide", "lincosamide", "phenicol")), str({k: (v["mean"], v["count"]) for k, v in gc.items()}))
# ---- flag & coverage
ef = {(r["split"], r["model"]): r for r in E["error_rate_by_flag"]}
u = ef[("NOVEL", "Proposed")]; ul = ef[("NOVEL", "LR-A")]
claim("Q26", "unseen-allele: unflagged isolates, Proposed and LR-A error rates equal within 0.5 points; flagged: Proposed far lower", abs(u["unflagged_error"] - ul["unflagged_error"]) < 0.005 and u["flagged_error"] < 0.5 * ul["flagged_error"], f"unflagged {u['unflagged_error']:.3f} vs {ul['unflagged_error']:.3f}; flagged {u['flagged_error']:.3f} vs {ul['flagged_error']:.3f}")
tp = ef[("TEMPORAL", "Proposed")]
claim("Q27", "temporal: error rate in flagged isolates several-fold (>=3x) that of unflagged (Proposed)", tp["flagged_error"] >= 3 * tp["unflagged_error"], f"{tp['flagged_error']:.3f} vs {tp['unflagged_error']:.3f} = {tp['flagged_error']/tp['unflagged_error']:.2f}x")
h4 = S["H4_novelty_flag_temporal"]["Proposed"]
claim("Q28", "CMH odds ratio >1 with CI excluding 1; Breslow-Day heterogeneity significant (so OR not constant)", h4["or_lo"] > 1 and h4["breslow_day_p"] < 0.05, f"OR {h4['pooled_or']:.2f} [{h4['or_lo']:.2f},{h4['or_hi']:.2f}], BD p={h4['breslow_day_p']:.2g}")
cu = RC["coverage_unseen"]
print("coverage_unseen keys:", list(cu.keys()) if isinstance(cu, dict) else type(cu))
nv = S["H3_equivalence"]
claim("Q29", "equivalence (+-0.02) established for RAND and GROUP with CI inside the margin", all(r["equivalent"] and r["ci_within_margin"] for r in nv if r["split"] in ("RAND", "GROUP")), "; ".join(f"{r['split']} HL {r['hl']:+.4f} [{r['hl_lo']:+.4f},{r['hl_hi']:+.4f}]" for r in nv))
claim("Q30", "Proposed nominally slightly better than LR-A under RAND/GROUP (HL > 0)", all(r["hl"] > 0 for r in nv if r["split"] in ("RAND", "GROUP")), "same rows as Q29")

# ---- exploratory experiments E1 (tuned baselines), E2 (whole-family hold-out), E3 (dose-response); results/review2_stats.json
R2 = json.load(open(R / "review2_stats.json")); c2 = {(r["split"], r["a"], r["b"]): r for r in R2["comparisons"]}
tun = [r for r in R2["comparisons"] if r["experiment"] == "E1" and r["a"].endswith("-cv") and r["b"] == r["a"][:-3]]
claim("Q31", "tuning by inner cross-validation changed mean balanced accuracy by <= 0.007 for every model and regime", len(tun) == 6 and max(abs(r["mean_diff"]) for r in tun) <= 0.007, f"max |diff| = {max(abs(r['mean_diff']) for r in tun):.4f} over {len(tun)} comparisons")
ok32 = all(c2[(s, "Proposed-cv", b)]["hl_lo"] > 0 for s in ("NOVEL", "TEMPORAL") for b in ("LR-A-cv", "GBT-A-cv"))
claim("Q32", "tuned Proposed exceeds tuned LR-A and tuned GBT-A in both regimes (HL interval excludes zero)", ok32, "; ".join(f"{s}/{b}: {c2[(s,'Proposed-cv',b)]['hl']:+.4f} [{c2[(s,'Proposed-cv',b)]['hl_lo']:+.4f},{c2[(s,'Proposed-cv',b)]['hl_hi']:+.4f}]" for s in ("NOVEL", "TEMPORAL") for b in ("LR-A-cv", "GBT-A-cv")))
ok33 = all(c2[(s, "Proposed", b)]["hl_lo"] > 0 for s in ("NOVEL", "TEMPORAL") for b in ("LR-A-cv", "GBT-A-cv"))
claim("Q33", "untuned Proposed also exceeds both tuned baselines in both regimes", ok33, "; ".join(f"{s}/{b}: lo {c2[(s,'Proposed',b)]['hl_lo']:+.4f}" for s in ("NOVEL", "TEMPORAL") for b in ("LR-A-cv", "GBT-A-cv")))
e2a = c2[("NOVELFAM", "Proposed", "LR-A")]; e2g = c2[("NOVELFAM", "Proposed", "GBT-A")]; e2r = c2[("NOVELFAM", "Proposed", "R1")]; e2s = c2[("NOVELFAM-vs-NOVEL", "gain_NOVELFAM", "gain_NOVEL")]
claim("Q34", "whole-family hold-out: Proposed exceeds LR-A and GBT-A (CI excludes zero) but not R1 (CI includes zero)", e2a["hl_lo"] > 0 and e2g["hl_lo"] > 0 and e2r["hl_lo"] < 0 < e2r["hl_hi"], f"LR-A {e2a['hl']:+.4f} [{e2a['hl_lo']:+.4f},{e2a['hl_hi']:+.4f}]; GBT-A lo {e2g['hl_lo']:+.4f}; R1 [{e2r['hl_lo']:+.4f},{e2r['hl_hi']:+.4f}]")
claim("Q35", "the gain over LR-A is smaller with whole families withheld than with alleles withheld on the same pairs (HL of difference < 0, CI excludes zero) but remains positive", e2s["hl_hi"] < 0 and R2["E2_same_pairs"]["mean_gain_novelfam"] > 0, f"HL {e2s['hl']:+.4f} [{e2s['hl_lo']:+.4f},{e2s['hl_hi']:+.4f}]; mean gains {R2['E2_same_pairs']['mean_gain_novelfam']:+.4f} vs {R2['E2_same_pairs']['mean_gain_novel']:+.4f}")
sg = {r["org"]: r["mean_gain"] for r in R2["E2_species_gain"]}
claim("Q36", "whole-family gain largest in Salmonella and < 0.05 in E. coli, Klebsiella, P. aeruginosa", max(sg, key=sg.get) == "Salmonella" and all(sg[o] < 0.05 for o in ("Escherichia_coli_Shigella", "Klebsiella", "Pseudomonas_aeruginosa")), str({k: round(v, 3) for k, v in sg.items()}))
d3 = {(r["split"], r["coverage"]): r for r in R2["E3_dose_response"]}
claim("Q37", "dose-response: NOVEL gain rises with family coverage (rho>0, p<0.05), unrelated to class coverage (|rho|<0.1); TEMPORAL: no relation with family coverage (p>0.05)", d3[("NOVEL", "family")]["spearman_rho"] > 0 and d3[("NOVEL", "family")]["p_unadjusted"] < 0.05 and abs(d3[("NOVEL", "class")]["spearman_rho"]) < 0.1 and d3[("TEMPORAL", "family")]["p_unadjusted"] > 0.05, "; ".join(f"{k[0]}/{k[1]}: rho {v['spearman_rho']:+.3f} p {v['p_unadjusted']:.3f}" for k, v in d3.items()))

# ---- exploratory safeguard experiments E4 (abstention), E5 (conformal), E6 (adaptation); results/review3_stats.json (DEVIATIONS.md D7)
R3 = json.load(open(R / "review3_stats.json")); c3 = {r["label"]: r for r in R3["comparisons"]}
sel = {(r["split"], r["model"], r["rule"], round(r["coverage"], 2), r["metric"]): r["mean"] for r in R3["E4_selective_means"]}
e5 = {(r["split"], r["model"], r["design"], r["variant"], r["metric"]): r["mean"] for r in R3["E5_means"]}
e6 = {(r["model"], r["k"], r["metric"]): r["mean"] for r in R3["E6_means"]}
lvl = {(r["split"], r["model"], r["level"]): r for r in R3["E4_error_by_level"]}
sp2 = ("NOVEL", "TEMPORAL")
claim("Q38", "E4: withholding the 10% least confident calls lowers the Proposed model's balanced error in both regimes and captures more errors than random (10%) and than withholding by novelty level",
      all(sel[(s, "Proposed", "CONF", 0.9, "ber")] < sel[(s, "Proposed", "NONE", 1.0, "ber")] and sel[(s, "Proposed", "CONF", 0.9, "cap_err")] > 0.10 and sel[(s, "Proposed", "CONF", 0.9, "cap_err")] > sel[(s, "Proposed", "LEVEL", 0.9, "cap_err")] for s in sp2),
      "; ".join(f"{s}: none {sel[(s,'Proposed','NONE',1.0,'ber')]:.3f} conf {sel[(s,'Proposed','CONF',0.9,'ber')]:.3f} cap {sel[(s,'Proposed','CONF',0.9,'cap_err')]:.2f} vs level cap {sel[(s,'Proposed','LEVEL',0.9,'cap_err')]:.2f}" for s in sp2))
claim("Q39", "E4: for the Proposed model, novelty level alone is better than random withholding but worse than confidence",
      all(sel[(s, "Proposed", "CONF", 0.9, "ber")] < sel[(s, "Proposed", "LEVEL", 0.9, "ber")] < sel[(s, "Proposed", "RAND", 0.9, "ber")] for s in sp2),
      "; ".join(f"{s}: conf {sel[(s,'Proposed','CONF',0.9,'ber')]:.4f} < level {sel[(s,'Proposed','LEVEL',0.9,'ber')]:.4f} < random {sel[(s,'Proposed','RAND',0.9,'ber')]:.4f}" for s in sp2))
pc = [c3[f"E4 PRIMARY COMB_l0.5 vs CONF [{s}, Proposed, cov 0.9]"] for s in sp2]
oth = [c3[f"E4 COMB_l0.5 vs CONF [{s}, {m}, cov 0.9]"] for s in sp2 for m in ("LR-A", "GBT-A")]
claim("Q40", "E4 primary: the combined rule (confidence + 0.5 x level) leaves MORE error than confidence alone for Proposed in both regimes (HL > 0, Holm p < 0.05, difference about half a percentage point); for LR-A and GBT-A the HL interval includes zero",
      all(r["hl"] > 0 and r["wilcoxon_p_holm"] < 0.05 and 0.003 <= r["hl"] <= 0.007 for r in pc) and all(r["hl_lo"] < 0 < r["hl_hi"] for r in oth),
      "; ".join(f"{r['label']}: HL {r['hl']:+.4f} [{r['hl_lo']:+.4f},{r['hl_hi']:+.4f}] holm {r.get('wilcoxon_p_holm', float('nan')):.1e}" for r in pc + oth))
l10, l21 = {s: c3[f"E4 error level 1 vs 0 [{s}, Proposed]"] for s in sp2}, {s: c3[f"E4 error level 2 vs 1 [{s}, Proposed]"] for s in sp2}
claim("Q41", "E4: for Proposed, level 1 above level 0 under unseen-allele hold-out (CI excludes zero) and less clearly under temporal (CI includes zero); level 2 not clearly above level 1 (CI includes zero in both); for LR-A and GBT-A under unseen-allele hold-out error is higher at level 1 than level 2",
      l10["NOVEL"]["hl_lo"] > 0 and l10["TEMPORAL"]["hl_lo"] < 0 < l10["TEMPORAL"]["hl_hi"] and all(l21[s]["hl_lo"] < 0 < l21[s]["hl_hi"] for s in sp2) and all(lvl[("NOVEL", m, 1)]["error"] > lvl[("NOVEL", m, 2)]["error"] for m in ("LR-A", "GBT-A")),
      f"L1-L0 NOVEL [{l10['NOVEL']['hl_lo']:+.3f},{l10['NOVEL']['hl_hi']:+.3f}] TEMPORAL [{l10['TEMPORAL']['hl_lo']:+.3f},{l10['TEMPORAL']['hl_hi']:+.3f}]; L2-L1 NOVEL [{l21['NOVEL']['hl_lo']:+.3f},{l21['NOVEL']['hl_hi']:+.3f}] TEMPORAL [{l21['TEMPORAL']['hl_lo']:+.3f},{l21['TEMPORAL']['hl_hi']:+.3f}]; LR-A L1 {lvl[('NOVEL','LR-A',1)]['error']:.3f} L2 {lvl[('NOVEL','LR-A',2)]['error']:.3f}")
claim("Q42", "E5: class-conditional coverage of resistant isolates is below the nominal 0.90 for LR-A under unseen-allele hold-out and for both models under temporal hold-out (random calibration); the marginal variant covers resistant isolates worse than the class-conditional one in every cell",
      e5[("NOVEL", "LR-A", "RAND", "mondrian", "cov_R")] < 0.90 and all(e5[("TEMPORAL", m, "RAND", "mondrian", "cov_R")] < 0.90 for m in ("LR-A", "Proposed")) and all(e5[(s, m, "RAND", "marginal", "cov_R")] < e5[(s, m, "RAND", "mondrian", "cov_R")] for s in sp2 for m in ("LR-A", "Proposed")),
      "; ".join(f"{s}/{m}: mondrian {e5[(s,m,'RAND','mondrian','cov_R')]:.3f} marginal {e5[(s,m,'RAND','marginal','cov_R')]:.3f}" for s in sp2 for m in ("LR-A", "Proposed")))
sim_l, sim_p = c3["E5 cov_R: SIM vs RAND [NOVEL, LR-A]"], c3["E5 cov_R: SIM vs RAND [NOVEL, Proposed] PRIMARY"]; last_p = c3["E5 cov_R: LAST vs RAND [TEMPORAL, Proposed] PRIMARY"]
claim("Q43", "E5: shift-simulating calibration raises resistant-class coverage of LR-A (HL CI excludes zero) but not of Proposed (CI includes zero; Holm p > 0.05); most-recent calibration does not change Proposed's coverage under temporal hold-out; both pre-specified conformal contrasts are null",
      sim_l["hl_lo"] > 0 and sim_p["hl_lo"] < 0 < sim_p["hl_hi"] and sim_p["wilcoxon_p_holm"] > 0.05 and last_p["hl_lo"] < 0 < last_p["hl_hi"] and last_p["wilcoxon_p_holm"] > 0.05,
      f"LR-A SIM-RAND {sim_l['hl']:+.4f} [{sim_l['hl_lo']:+.4f},{sim_l['hl_hi']:+.4f}]; Proposed SIM-RAND {sim_p['hl']:+.4f} [{sim_p['hl_lo']:+.4f},{sim_p['hl_hi']:+.4f}] holm {sim_p['wilcoxon_p_holm']:.2f}; LAST-RAND {last_p['hl']:+.4f} [{last_p['hl_lo']:+.4f},{last_p['hl_hi']:+.4f}] holm {last_p['wilcoxon_p_holm']:.2f}")
tv = [e5[("TEMPORAL", m, d, "mondrian", "cov_R")] for m in ("LR-A", "Proposed") for d in ("RAND", "SIM", "LAST")]
claim("Q44", "E5: under temporal hold-out no calibration design brings the coverage of resistant isolates to the nominal 0.90 for either model", max(tv) < 0.90, f"range {min(tv):.3f}-{max(tv):.3f}")
claim("Q45", "E5: shift-simulating calibration enlarges LR-A's sets and lowers the base balanced accuracy of the underlying LR-A model under unseen-allele hold-out",
      e5[("NOVEL", "LR-A", "SIM", "mondrian", "size")] > e5[("NOVEL", "LR-A", "RAND", "mondrian", "size")] and e5[("NOVEL", "LR-A", "SIM", "mondrian", "ba_base")] < e5[("NOVEL", "LR-A", "RAND", "mondrian", "ba_base")],
      f"size {e5[('NOVEL','LR-A','RAND','mondrian','size')]:.3f}->{e5[('NOVEL','LR-A','SIM','mondrian','size')]:.3f}; base BA {e5[('NOVEL','LR-A','RAND','mondrian','ba_base')]:.3f}->{e5[('NOVEL','LR-A','SIM','mondrian','ba_base')]:.3f}")
pm = c3["E5 cov_R: Proposed vs LR-A [NOVEL, RAND]"]
claim("Q46", "E5: under random calibration Proposed covers resistant isolates better than LR-A under unseen-allele hold-out (HL CI excludes zero)", pm["hl_lo"] > 0, f"HL {pm['hl']:+.4f} [{pm['hl_lo']:+.4f},{pm['hl_hi']:+.4f}]")
g6 = {k: R3["E6_gain_by_k"][str(k)]["mean_gain"] for k in (0, 1, 3, 10)}; pr6 = c3["E6 PRIMARY gain of Proposed over LR-A: k=0 minus k=10"]; k10 = c3["E6 BA: Proposed vs LR-A at k=10"]
claim("Q47", "E6: balanced accuracy of LR-A and GBT-A rises with k; the gain of Proposed over LR-A falls monotonically from k=0 to k=10; the primary contrast is positive (CI excludes zero, Holm p < 0.05); the gain at k=10 stays positive (CI excludes zero); no k brings LR-A within 0.01 of Proposed",
      all(e6[(m, 10, "ba")] > e6[(m, 0, "ba")] for m in ("LR-A", "GBT-A")) and g6[0] > g6[1] > g6[3] > g6[10] > 0 and pr6["hl_lo"] > 0 and pr6["wilcoxon_p_holm"] < 0.05 and k10["hl_lo"] > 0 and R3["E6_smallest_k_within_0.01"] is None,
      f"gains {[round(g6[k], 3) for k in (0, 1, 3, 10)]}; primary HL {pr6['hl']:+.4f} [{pr6['hl_lo']:+.4f},{pr6['hl_hi']:+.4f}]; k=10 HL {k10['hl']:+.4f} [{k10['hl_lo']:+.4f},{k10['hl_hi']:+.4f}]")

claim("Q48", "E6: GBT-A balanced accuracy changes little from k=0 to k=3 (< 0.015) and rises by more than 0.04 between k=3 and k=10",
      (e6[("GBT-A", 3, "ba")] - e6[("GBT-A", 0, "ba")]) < 0.015 and (e6[("GBT-A", 10, "ba")] - e6[("GBT-A", 3, "ba")]) > 0.04,
      f"GBT-A BA at k=0,1,3,10: {[round(e6[('GBT-A', k, 'ba')], 3) for k in (0, 1, 3, 10)]}")

bad = [o for o in out if not o[2]]
json.dump([dict(id=o[0], claim=o[1], passed=o[2], evidence=o[3]) for o in out], open(pathlib.Path(__file__).with_name("qualitative_claims_check.json"), "w"), indent=1)
print(f"\n{len(out) - len(bad)}/{len(out)} qualitative claims pass")
sys.exit(1 if bad else 0)
