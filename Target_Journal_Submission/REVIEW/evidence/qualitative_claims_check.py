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

bad = [o for o in out if not o[2]]
json.dump([dict(id=o[0], claim=o[1], passed=o[2], evidence=o[3]) for o in out], open(pathlib.Path(__file__).with_name("qualitative_claims_check.json"), "w"), indent=1)
print(f"\n{len(out) - len(bad)}/{len(out)} qualitative claims pass")
sys.exit(1 if bad else 0)
