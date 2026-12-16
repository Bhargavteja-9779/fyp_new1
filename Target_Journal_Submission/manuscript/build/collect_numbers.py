"""Collect every number used in the manuscript from machine-generated result files.  V[key] is the formatted string, SRC[key] the file/field it came from.
The manuscript text only references keys, so a number cannot be typed by hand; build_manuscript.py also writes claim_evidence_map.csv from this table."""
import json, pathlib, sys
import numpy as np, pandas as pd
CODE = pathlib.Path(__file__).resolve().parents[2] / "code"; RES = CODE.parent / "results"; TAB = CODE.parent / "tables"
sys.path.insert(0, str(CODE))
V, SRC = {}, {}

def s3(x):
    """Signed 3-decimal format; switches to 4 decimals when a non-zero value would print as +0.000 / -0.000."""
    if abs(x) < 5e-5: return "0.000"          # numerical zero (e.g. -1e-16 from the Hodges-Lehmann estimator) is printed unsigned
    t = f"{x:+.3f}"
    return f"{x:+.4f}" if t in ("+0.000", "-0.000") else t

def put(k, val, src, fmt="{:.3f}"):
    if fmt == "{:+.3f}" and isinstance(val, (float, np.floating)): V[k] = s3(float(val)); SRC[k] = src; return
    V[k] = fmt.format(val) if isinstance(val, (float, np.floating, int, np.integer)) and fmt else str(val); SRC[k] = src

def ci(lo, hi, nd=3): return f"{lo:.{nd}f} to {hi:.{nd}f}"

def p_fmt(p):
    if p is None or (isinstance(p, float) and np.isnan(p)): return "NA"
    if p < 1e-4: return "<0.0001"
    return f"{p:.4f}" if p < 0.001 else f"{p:.3f}"

def build():
    S = json.load(open(RES / "statistics.json")); M = json.load(open(RES / "metrics.json")); E = json.load(open(RES / "error_analysis.json"))
    LA = json.load(open(RES / "leakage_audit.json")); EB = json.load(open(RES / "efficiency_benchmark.json"))["models"]
    summ = pd.read_csv(RES / "summary_by_split_model.csv"); df = pd.read_csv(RES / "raw_results.csv")
    rob = pd.read_csv(RES / "robustness_summary.csv"); tax = pd.read_csv(RES / "error_taxonomy.csv"); tri = pd.read_csv(RES / "flag_triage.csv")
    t1 = pd.read_csv(TAB / "table1_dataset.csv")
    # ---- dataset
    tot = t1[t1.Species == "Total"].iloc[0]
    put("n_isolates", int(tot.Isolates), "tables/table1_dataset.csv", "{:,}"); put("n_pairs", int(tot.Pairs), "tables/table1_dataset.csv", "{}")
    put("n_calls", int(tot.Labelled_calls), "tables/table1_dataset.csv", "{:,}")
    sp = t1[t1.Species != "Total"]
    put("n_species", len(sp), "tables/table1_dataset.csv", "{}")
    put("n_rows_main", M["n_rows"], "results/metrics.json", "{:,}")
    for _, r in sp.iterrows():
        k = r.Species.replace(" ", "_").replace("/", "_").replace(".", "")
        put(f"pairs_{k}", int(r.Pairs), "tables/table1_dataset.csv", "{}"); put(f"iso_{k}", int(r.Isolates), "tables/table1_dataset.csv", "{:,}")
    from src.preprocessing.features import get_store
    known = tot_occ = 0; na = nh = nk = 0; res_frac = []
    for org in sorted(df.org.unique()):
        st = get_store(org, str(CODE / "data/processed"), str(CODE / "data/reference"))
        occ = np.asarray(st.blocks["A"].sum(0)).ravel(); kn = st.a_meta["known"].values.astype(bool)
        known += occ[kn].sum(); tot_occ += occ.sum(); na += st.blocks["A"].shape[1]; nh += st.blocks["H"].shape[1]; nk += st.blocks["K"].shape[1]
    put("pct_tokens_resolved", 100 * known / tot_occ, "recomputed from feature stores (a_meta.known)", "{:.1f}")
    put("n_allele_features", na, "feature stores (sum over species)", "{:,}"); put("n_hier_features", nh, "feature stores", "{:,}"); put("n_class_features", nk, "feature stores", "{:,}")
    put("year_min", int(sp.Year_min.min()), "table1"); put("year_max", int(sp.Year_max.max()), "table1")
    V["year_min"] = str(int(sp.Year_min.min())); V["year_max"] = str(int(sp.Year_max.max()))
    put("res_frac_overall", float(np.average(sp.Resistant_fraction, weights=sp.Labelled_calls)), "tables/table1_dataset.csv (call-weighted)", "{:.3f}")
    # ---- splits counts
    cnt = df[df.model == "Proposed"].groupby("split").agg(n_pairs=("drug", lambda s: s.groupby(df.loc[s.index, "org"]).nunique().sum()), n=("split_id", "nunique"))
    for s in ["RAND", "GROUP", "TEMPORAL", "NOVEL"]:
        sub = df[(df.model == "Proposed") & (df.split == s)]
        put(f"npairs_{s}", sub[["org", "drug"]].drop_duplicates().shape[0], "raw_results.csv", "{}")
        put(f"nsplits_{s}", sub[["org", "drug", "split_id"]].drop_duplicates().shape[0], "raw_results.csv", "{}")
    put("nfits_main", len(df), "raw_results.csv", "{:,}")
    # ---- headline metrics
    for _, r in summ.iterrows():
        k = f"{r.metric}_{r.model}_{r.split}"
        put(k, r["mean"], "results/summary_by_split_model.csv"); put(k + "_lo", r.lo, "summary_by_split_model.csv"); put(k + "_hi", r.hi, "summary_by_split_model.csv")
        V[k + "_ci"] = f"{r['mean']:.3f} (95% CI {r.lo:.3f}–{r.hi:.3f})"; SRC[k + "_ci"] = "results/summary_by_split_model.csv"
    # ---- confirmatory
    for r in S["confirmatory"]:
        k = f"conf_{r['split']}_{r['comparator']}"
        for f_, fm in [("n", "{}"), ("mean_a", "{:.3f}"), ("mean_b", "{:.3f}"), ("mean_diff", "{:+.3f}"), ("hl", "{:+.3f}"), ("hl_lo", "{:+.3f}"), ("hl_hi", "{:+.3f}"),
                       ("wins", "{}"), ("ties", "{}"), ("losses", "{}"), ("rank_biserial", "{:.2f}")]:
            put(f"{k}_{f_}", r[f_], "results/statistics.json:confirmatory", fm)
        V[f"{k}_p"] = p_fmt(r["wilcoxon_p"]); V[f"{k}_holm"] = p_fmt(r["wilcoxon_p_holm"]); SRC[f"{k}_p"] = SRC[f"{k}_holm"] = "results/statistics.json:confirmatory"
        V[f"{k}_hlci"] = f"{s3(r['hl'])}, 95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])}"; SRC[f"{k}_hlci"] = "statistics.json:confirmatory"
    for r in S["confirmatory_one_pair_per_class"]:
        k = f"sens_{r['split']}_{r['comparator']}"
        for f_, fm in [("n", "{}"), ("mean_diff", "{:+.3f}"), ("hl", "{:+.3f}"), ("hl_lo", "{:+.3f}"), ("hl_hi", "{:+.3f}")]:
            put(f"{k}_{f_}", r[f_], "statistics.json:confirmatory_one_pair_per_class", fm)
        V[f"{k}_holm"] = p_fmt(r["wilcoxon_p_holm"]); SRC[f"{k}_holm"] = "statistics.json:confirmatory_one_pair_per_class"
    for r in S["mixed_effects_sensitivity"]:
        k = f"mixed_{r['split']}_{r['comparator']}"
        V[k] = f"{s3(r['estimate'])} (95% CI {s3(r['lo'])} to {s3(r['hi'])})"; SRC[k] = "statistics.json:mixed_effects_sensitivity"
    for r in S["H3_equivalence"]:
        k = f"h3_{r['split']}"
        put(k + "_diff", r["mean_diff"], "statistics.json:H3_equivalence", "{:+.4f}"); V[k + "_hlci"] = f"{r['hl']:+.4f}, 95% CI {r['hl_lo']:+.4f} to {r['hl_hi']:+.4f}"; SRC[k + "_hlci"] = "statistics.json:H3_equivalence"
        V[k + "_p"] = p_fmt(r["tost_p"]); SRC[k + "_p"] = "statistics.json:H3_equivalence"
        V[k + "_lo"] = f"{r['hl_lo']:+.4f}"; V[k + "_hi"] = f"{r['hl_hi']:+.4f}"
        V[k + "_hl"] = f"{r['hl']:+.4f}"
    # ---- H4 / flag
    for m, r in S["H4_novelty_flag_temporal"].items():
        k = f"h4_{m}"
        put(k + "_errflag", 100 * r["err_rate_flagged"], "statistics.json:H4", "{:.1f}"); put(k + "_errunfl", 100 * r["err_rate_unflagged"], "statistics.json:H4", "{:.1f}")
        V[k + "_or"] = f"{r['pooled_or']:.2f} (95% CI {r['or_lo']:.2f}–{r['or_hi']:.2f})"; SRC[k + "_or"] = "statistics.json:H4"
        V[k + "_p"] = "<0.0001" if r["cmh_p"] < 1e-4 else f"{r['cmh_p']:.4f}"; SRC[k + "_p"] = "statistics.json:H4"
        put(k + "_strata", r["n_strata"], "statistics.json:H4", "{}"); put(k + "_nflag", r["flagged"], "statistics.json:H4", "{:,}"); put(k + "_nunfl", r["unflagged"], "H4", "{:,}")
    for r in E["error_rate_by_flag"]:
        k = f"flagerr_{r['split']}_{r['model']}"
        put(k + "_fl", 100 * r["flagged_error"], "error_analysis.json", "{:.1f}"); put(k + "_un", 100 * r["unflagged_error"], "error_analysis.json", "{:.1f}")
    for r in E["triage_pooled"]:
        k = f"triage_{r['split']}_{r['model']}"
        put(k + "_workload", 100 * r["workload"], "error_analysis.json", "{:.1f}"); put(k + "_capture", 100 * r["capture"], "error_analysis.json", "{:.1f}"); put(k + "_lift", r["lift"], "error_analysis.json", "{:.1f}")
        put(k + "_precision", 100 * r["precision"], "error_analysis.json", "{:.1f}")
    for s_, r in E["triage_pair_summary"].items():
        put(f"triagepair_{s_}_lift", r["median_lift"], "error_analysis.json", "{:.2f}"); put(f"triagepair_{s_}_fracgt1", 100 * r["frac_pairs_lift_gt1"], "error_analysis.json", "{:.0f}")
    for _, r in tax[tax.model == "Proposed"].iterrows():
        put(f"tax_{r.split}_{r.error_class.split(':')[0]}_{r.error_class.split(': ')[1].split(' ')[0]}", 100 * r.share_of_errors, "error_taxonomy.csv", "{:.0f}")
    for _, r in tax[tax.model == "Proposed"].iterrows():
        put("taxfull_" + r.split + "_" + r.error_class.replace(": ", "_").replace(" ", "_"), 100 * r.share_of_errors, "error_taxonomy.csv", "{:.0f}")
    # ---- ablation
    ab = pd.DataFrame(S["ablation"]); abp = ab[ab.ref == "Proposed"]
    for _, r in abp.iterrows():
        k = f"abl_{r.split}_{r.model}"
        put(k + "_diff", r.mean_diff, "statistics.json:ablation", "{:+.4f}"); put(k + "_hl", r.hl, "statistics.json:ablation", "{:+.4f}")
        V[k + "_hlci"] = f"{r.hl:+.4f} (95% CI {r.hl_lo:+.4f} to {r.hl_hi:+.4f})"; SRC[k + "_hlci"] = "statistics.json:ablation"
        V[k + "_pbh"] = p_fmt(r.wilcoxon_p_bh); SRC[k + "_pbh"] = "statistics.json:ablation"
        V[k + "_wtl"] = f"{int(r.wins)}/{int(r.ties)}/{int(r.losses)}"; SRC[k + "_wtl"] = "statistics.json:ablation"
    # ---- C sensitivity
    for r in S["C_sensitivity"]:
        k = f"csens_{r['split']}_{r['kind']}_{r['C']:g}"
        put(k + "_diff", r["mean_diff"], "statistics.json:C_sensitivity", "{:+.3f}"); V[k + "_hlci"] = f"{s3(r['hl'])} (95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])})"; SRC[k + "_hlci"] = "statistics.json:C_sensitivity"
    # ---- per species
    ps = pd.DataFrame(S["per_species_gain_vs_LR-A"])
    for s_ in ["NOVEL", "TEMPORAL"]:
        g = ps[ps.split == s_]
        put(f"nspecies_pos_{s_}", int((g.mean_gain > 0).sum()), "statistics.json:per_species_gain_vs_LR-A", "{}"); put(f"nspecies_{s_}", len(g), "statistics.json:per_species_gain_vs_LR-A", "{}")
        for _, r in g.iterrows(): put(f"spgain_{s_}_{r.org}", r.mean_gain, "statistics.json:per_species_gain_vs_LR-A", "{:+.3f}")
    # the prose names N. gonorrhoeae as the smallest unseen-allele gain and the only negative temporal gain: fail the build if the data disagree
    _g = ps[ps.split == "NOVEL"]; assert _g.loc[_g.mean_gain.idxmin(), "org"] == "Neisseria_gonorrhoeae", "text names N. gonorrhoeae as smallest NOVEL gain"
    _g = ps[ps.split == "TEMPORAL"]; assert list(_g[_g.mean_gain <= 0].org) == ["Neisseria_gonorrhoeae"], "text names N. gonorrhoeae as the only non-positive TEMPORAL gain"
    for s_, lst in E["gain_by_class"].items():
        for r in lst: put(f"gainclass_{s_}_{r['drug_class']}", r["mean"], "error_analysis.json:gain_by_class", "{:+.3f}"); put(f"gainclass_n_{s_}_{r['drug_class']}", r["count"], "error_analysis.json:gain_by_class", "{}")
    # ---- review-driven checks (review_checks.json, family_recall.csv)
    RC = json.load(open(RES / "review_checks.json")); src = "review_checks.json"
    for m in RC["negative_control_means"]:
        k = f"neg_mean_{m['model']}_{m['split']}"
        put(k, m["mean"], src); V[k + "_ci"] = f"{m['mean']:.3f} ({m['lo']:.3f}–{m['hi']:.3f})"; SRC[k + "_ci"] = src
    for r in RC["negative_control"]:
        k = f"neg_{r['split']}_{r['a']}_vs_{r['b']}"
        V[k + "_hlci"] = f"{s3(r['hl'])} (95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])})"; V[k + "_wtl"] = f"{r['wins']}/{r['ties']}/{r['losses']}"
        V[k + "_pbh"] = p_fmt(r["wilcoxon_p_bh"]); V[k + "_hl"] = s3(r["hl"]); V[k + "_diff"] = s3(r["mean_diff"])
        for suf in ("_hlci", "_wtl", "_pbh", "_hl", "_diff"): SRC[k + suf] = src + ":negative_control"
    for w in RC["isolate_weighted"]:
        k = f"wt_{w['split']}"
        V[k + "_ci"] = f"{s3(w['weighted_mean_diff'])} (95% CI {s3(w['lo'])} to {s3(w['hi'])})"; SRC[k + "_ci"] = src + ":isolate_weighted"
        put(k + "_unw", w["unweighted_mean_diff"], src + ":isolate_weighted", "{:+.3f}")
    for sp_, c in RC["coverage_unseen"].items():
        for f_, nm in [("family_seen", "fam"), ("anyH_seen", "anyh"), ("class_seen", "cls"), ("flagged_fully_covered", "full"), ("flagged_share", "flagshare")]:
            put(f"cov_{sp_}_{nm}", 100 * c[f_], src + ":coverage_unseen", "{:.0f}")
        put(f"cov_{sp_}_occ", c["occ"], src + ":coverage_unseen", "{:,}")
    fam = pd.read_csv(RES / "family_recall.csv")
    for _, r in fam.iterrows():
        k = f"fam_{r.family}"
        put(k + "_n", int(r.n_resistant_carrier_draws), "family_recall.csv", "{:,}"); put(k + "_pairs", int(r.n_pairs), "family_recall.csv", "{}")
        for m in ("Proposed", "LR-A", "GBT-A", "R1"): put(f"{k}_{m}", 100 * r[f"recall_{m}"], "family_recall.csv", "{:.0f}")
    put("fam_n_families", len(fam), "family_recall.csv", "{}"); put("fam_total_draws", int(fam.n_resistant_carrier_draws.sum()), "family_recall.csv", "{:,}")
    # ---- species jackknife (review_checks.json["species_jackknife"])
    for sp_ in ("NOVEL", "TEMPORAL"):
        jk = [r for r in RC["species_jackknife"] if r["split"] == sp_ and r["left_out"] != "none"]
        put(f"jk_{sp_}_hl_min", min(r["hl"] for r in jk), src + ":species_jackknife", "{:+.3f}"); put(f"jk_{sp_}_hl_max", max(r["hl"] for r in jk), src + ":species_jackknife", "{:+.3f}")
        put(f"jk_{sp_}_lo_min", min(r["hl_lo"] for r in jk), src + ":species_jackknife", "{:+.4f}")
        put(f"jk_{sp_}_n_excl0", sum(r["hl_lo"] > 0 for r in jk), src + ":species_jackknife", "{}"); put(f"jk_{sp_}_n", len(jk), src + ":species_jackknife", "{}")
    # ---- AMRFinderPlus database versions behind the genotype lists (data/processed isolates; rebuilt by the "data" stage)
    from scipy.stats import spearmanr
    PROC = RES.parent / "code" / "data" / "processed"
    iv = pd.concat([pd.read_pickle(f)[["year", "refgene_db_version"]] for f in sorted(PROC.glob("*.isolates.pkl.gz"))]).dropna()
    vd = pd.to_datetime(iv.refgene_db_version.astype(str).str.extract(r"(\d{4}-\d{2}-\d{2})")[0])
    put("dbver_n", iv.refgene_db_version.nunique(), "data/processed isolates", "{}"); put("dbver_min", vd.min().strftime("%Y-%m-%d"), "data/processed isolates", "{}"); put("dbver_max", vd.max().strftime("%Y-%m-%d"), "data/processed isolates", "{}")
    put("dbver_rho_year", spearmanr(iv.year, vd.map(pd.Timestamp.toordinal)).statistic, "data/processed isolates", "{:.2f}")
    # ---- run 1 (hash-order feature vocabulary) versus run 2 (deterministic; primary): see experiments/DEVIATIONS.md D4
    import run_comparison
    _A, _C, rk = run_comparison.compute()
    for k_, v_ in rk.items(): put(k_, v_, "run_comparison.py", "{:.4f}" if "corr" not in k_ and "npairs" not in k_ else ("{:.3f}" if "corr" in k_ else "{}"))
    put("rr_max_hl_change", float((_C.hl_run2 - _C.hl_run1).abs().max()), "run_comparison.py", "{:.4f}")
    put("rr_all_holm_sig_run1", int((_C.holm_p_run1 < 0.05).sum()), "run_comparison.py", "{}"); put("rr_all_holm_sig_run2", int((_C.holm_p_run2 < 0.05).sum()), "run_comparison.py", "{}")
    # ---- composition of species groups and groups excluded by the inclusion rule (from the data snapshot)
    import gzip, json as _json
    SNAP = RES.parent / "code" / "data" / "snapshot"
    for grp, pref in [("Klebsiella", "Klebsiella pneumoniae"), ("Acinetobacter", "Acinetobacter baumannii"), ("Escherichia_coli_Shigella", "Escherichia coli")]:
        a_ = pd.read_csv(SNAP / f"{grp}.ast.tsv.gz", sep="\t", usecols=["target_acc", "scientific_name"]).drop_duplicates("target_acc")
        put(f"comp_{grp}_{pref.split()[0]}_share", 100 * a_.scientific_name.str.startswith(pref).mean(), f"snapshot/{grp}.ast.tsv.gz", "{:.0f}")
    for grp in ("Enterococcus_faecium", "Streptococcus_pneumoniae"):
        pv = _json.load(open(SNAP / f"{grp}.provenance.json")); put(f"excl_{grp}_sir", pv["rows_with_sir"], f"snapshot/{grp}.provenance.json", "{}")
    # ---- which element families carry the R1 rule's false resistance calls (descriptive, full data; results/r1_rule_elements_by_family.csv)
    rf = pd.read_csv(RES / "r1_rule_elements_by_family.csv")
    for org_, g in rf.groupby("org"):
        tot = g.susceptible.sum()
        for _, r in g.iterrows():
            put(f"r1fp_{org_}_{r.family}_share", 100 * r.susceptible / tot, "r1_rule_elements_by_family.csv", "{:.0f}")
            put(f"r1fp_{org_}_{r.family}_ppv", 100 * r.ppv, "r1_rule_elements_by_family.csv", "{:.0f}")
        top = g.sort_values("susceptible", ascending=False)
        put(f"r1fp_{org_}_top2_share", 100 * top.susceptible.head(2).sum() / tot, "r1_rule_elements_by_family.csv", "{:.0f}")
        put(f"r1fp_{org_}_top3_share", 100 * top.susceptible.head(3).sum() / tot, "r1_rule_elements_by_family.csv", "{:.0f}")
    # ---- H5, McNemar
    for sp_, v in S["H5_descriptive"].items():
        put(f"h5_{sp_}_best", v["best_allele_learner"], "statistics.json:H5_descriptive", "{}")
        for kk in ["vs_R1", "vs_R1b", "vs_R2", "vs_best"]:
            r = v.get(kk)
            if r:
                V[f"h5_{sp_}_{kk}"] = f"{s3(r['mean_diff'])}"; V[f"h5_{sp_}_{kk}_hlci"] = f"{s3(r['hl'])} (95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])})"; V[f"h5_{sp_}_{kk}_wtl"] = f"{r['wins']}/{r['ties']}/{r['losses']}"
                SRC[f"h5_{sp_}_{kk}"] = SRC[f"h5_{sp_}_{kk}_hlci"] = SRC[f"h5_{sp_}_{kk}_wtl"] = "statistics.json:H5_descriptive"
    for r in S["mcnemar_summary"]:
        k = f"mcn_{r['split']}_{r['comparator']}"
        put(k + "_better", r["proposed_sig_better"], "statistics.json:mcnemar_summary", "{}"); put(k + "_worse", r["comparator_sig_better"], "statistics.json:mcnemar_summary", "{}"); put(k + "_n", r["n_pairs"], "statistics.json:mcnemar_summary", "{}")
    for m, v in M["novel_carrier_recall_mean"].items(): put(f"carrier_recall_{m}", v, "metrics.json:novel_carrier_recall_mean", "{:.2f}")
    # ---- robustness
    for _, r in rob.iterrows():
        k = f"rob_{r.experiment}_{r.split}_{r.level}"
        for m in ["R1", "LR-A", "GBT-A", "Proposed"]:
            if not pd.isna(r.get(f"ba_{m}")): put(f"{k}_{m}", r[f"ba_{m}"], "results/robustness_summary.csv", "{:.3f}")
            if not pd.isna(r.get(f"delta_vs_unperturbed_{m}", np.nan)): put(f"{k}_d_{m}", r[f"delta_vs_unperturbed_{m}"], "robustness_summary.csv", "{:+.3f}")
        put(f"{k}_diffLRA", r["diff_vs_LR-A"], "robustness_summary.csv", "{:+.3f}"); put(f"{k}_pbhLRA", p_fmt(r["p_bh_vs_LR-A"]), "robustness_summary.csv", "{}"); put(f"{k}_wtlLRA", r["wtl_vs_LR-A"], "robustness_summary.csv", "{}")
        put(f"{k}_n", int(r.n_pairs), "robustness_summary.csv", "{}")
        if not pd.isna(r.get("diff_vs_R1", np.nan)): put(f"{k}_diffR1", r["diff_vs_R1"], "robustness_summary.csv", "{:+.3f}"); put(f"{k}_pbhR1", p_fmt(r["p_bh_vs_R1"]), "robustness_summary.csv", "{}"); put(f"{k}_wtlR1", r["wtl_vs_R1"], "robustness_summary.csv", "{}")
    # ---- leakage
    for s_, v in LA["residual_dependence"].items():
        put(f"leak_{s_}_cluster", 100 * v["cluster_mate_share_mean"], "results/leakage_audit.json", "{:.0f}"); put(f"leak_{s_}_twin", 100 * v["identical_genotype_share_mean"], "leakage_audit.json", "{:.0f}")
        put(f"leak_{s_}_agree", 100 * v["twin_label_agreement_mean"], "leakage_audit.json", "{:.1f}")
        put(f"leak_{s_}_err", 100 - 100 * v["twin_label_agreement_mean"], "leakage_audit.json", "{:.1f}")
    put("leak_nsplits", LA["n_splits_checked"], "leakage_audit.json", "{:,}")
    # ---- efficiency
    for m, v in EB.items():
        if m == "LOAD": continue
        put(f"eff_{m}_fit", v["fit_s"], "results/efficiency_benchmark.json", "{:.2f}"); put(f"eff_{m}_mem", v["extra_peak_mb"], "efficiency_benchmark.json", "{:.0f}"); put(f"eff_{m}_params", v["n_params"], "efficiency_benchmark.json", "{:,}"); put(f"eff_{m}_pred", v["predict_ms_per_isolate"], "efficiency_benchmark.json", "{:.4f}"); put(f"eff_{m}_nfeat", v["n_features"], "efficiency_benchmark.json", "{:,}")
    # ---- exploratory experiments E1 (tuned baselines) and E2 (whole-family hold-out); DEVIATIONS.md D5
    if (RES / "review2_stats.json").exists():
        R2 = json.load(open(RES / "review2_stats.json")); sr = "results/review2_stats.json"
        for r in R2.get("E1_means", []):
            k = f"e1_{r['split']}_{r['model']}_{r['metric']}"; put(k, r["mean"], sr); V[k + "_ci"] = f"{r['mean']:.3f} (95% CI {r['lo']:.3f}–{r['hi']:.3f})"; SRC[k + "_ci"] = sr
        for r in R2["comparisons"]:
            k = f"{'e1c' if r['experiment'] == 'E1' else 'e2c'}_{r['split']}_{r['a']}_vs_{r['b']}"
            V[k + "_hlci"] = f"{s3(r['hl'])} (95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])})"; V[k + "_hl"] = s3(r["hl"]); V[k + "_diff"] = s3(r["mean_diff"])
            V[k + "_wtl"] = f"{r['wins']}/{r['ties']}/{r['losses']}"; V[k + "_pbh"] = p_fmt(r["wilcoxon_p_bh"]); V[k + "_n"] = str(r["n"])
            for suf in ("_hlci", "_hl", "_diff", "_wtl", "_pbh", "_n"): SRC[k + suf] = sr
        tun = [abs(r["mean_diff"]) for r in R2["comparisons"] if r["experiment"] == "E1" and r["a"].endswith("-cv") and r["b"] == r["a"][:-3]]
        put("e1_maxabs_tuning_effect", max(tun), sr, "{:.3f}")
        for h in R2.get("E1_hyperparameters", []):
            for hp_, v in h["shares"].items():
                kk = f"e1hp_{h['split']}_{h['model']}_{hp_}"; V[kk] = f"{100 * v:.0f}"; SRC[kk] = sr
        if "E2_design" in R2:
            d = R2["E2_design"]
            for k_, f_ in [("e2_n_pairs", "{}"), ("e2_n_draws", "{:,}"), ("e2_mean_cand", "{:.1f}"), ("e2_mean_held", "{:.1f}")]:
                put(k_, {"e2_n_pairs": d["n_pairs"], "e2_n_draws": d["n_draws"], "e2_mean_cand": d["mean_cand_families"], "e2_mean_held": d["mean_withheld_families"]}[k_], sr, f_)
            for o, n_ in d["pairs_per_species"].items(): put(f"e2_pairs_{o}", n_, sr, "{}")
        for r in R2.get("E2_means", []):
            k = f"e2_{r['model']}_{r['metric']}"; put(k, r["mean"], sr); V[k + "_ci"] = f"{r['mean']:.3f} (95% CI {r['lo']:.3f}–{r['hi']:.3f})"; SRC[k + "_ci"] = sr
        for r in R2.get("E2_carrier_recall", []): put(f"e2_recall_{r['model']}", 100 * r["carrier_recall"], sr, "{:.0f}")
        if "E2_same_pairs" in R2:
            for k_, v_ in R2["E2_same_pairs"].items(): put(f"e2same_{k_}", v_, sr, "{:+.3f}" if "gain" in k_ else ("{}" if k_ == "n" else "{:.3f}"))
        for r in R2.get("E3_dose_response", []):
            k = f"e3_{r['split']}_{r['coverage']}"
            put(k + "_rho", r["spearman_rho"], sr, "{:+.2f}"); put(k + "_p", r["p_unadjusted"], sr, "{:.3f}"); put(k + "_n", r["n_pairs"], sr, "{}"); put(k + "_share", 100 * r["mean_share"], sr, "{:.0f}")
        for r in R2.get("E2_species_gain", []): put(f"e2sp_{r['org']}", r["mean_gain"], sr, "{:+.3f}"); put(f"e2sp_n_{r['org']}", r["n_pairs"], sr, "{}")
    # ---- exploratory deployment-safeguard experiments E4 (abstention), E5 (class-conditional conformal), E6 (adaptation); DEVIATIONS.md D7
    if (RES / "review3_stats.json").exists():
        R3 = json.load(open(RES / "review3_stats.json")); sr = "results/review3_stats.json"
        nm = lambda x: str(x).replace(".", "p").replace("-", "_")
        def cmp_keys(k, r):
            V[k + "_hlci"] = f"{s3(r['hl'])} (95% CI {s3(r['hl_lo'])} to {s3(r['hl_hi'])})"; V[k + "_hl"] = s3(r["hl"]); V[k + "_diff"] = s3(r["mean_diff"])
            V[k + "_wtl"] = f"{r['wins']}/{r['ties']}/{r['losses']}"; V[k + "_pbh"] = p_fmt(r.get("wilcoxon_p_bh", r["wilcoxon_p"])); V[k + "_p"] = p_fmt(r["wilcoxon_p"])
            V[k + "_pholm"] = p_fmt(r["wilcoxon_p_holm"]) if r.get("wilcoxon_p_holm") is not None else "NA"; V[k + "_n"] = str(r["n"])
            for suf in ("_hlci", "_hl", "_diff", "_wtl", "_pbh", "_p", "_pholm", "_n"): SRC[k + suf] = sr
        # E4
        put("e4_flag_level_mismatch", R3["E4_check_flag_vs_level_mismatches"], sr, "{}")
        for r in R3["E4_selective_means"]:
            k = f"e4m_{r['split']}_{nm(r['model'])}_{nm(r['rule'])}_{int(round(100 * r['coverage']))}_{r['metric']}"
            if r["metric"].startswith("cap_"): put(k, 100 * r["mean"], sr, "{:.0f}")
            else: put(k, r["mean"], sr, "{:.3f}")
            V[k + "_n"] = str(r["n"]); SRC[k + "_n"] = sr
        for r in R3["E4_error_by_level"]:
            k = f"e4lvl_{r['split']}_{nm(r['model'])}_{r['level']}"
            put(k + "_err", 100 * r["error"], sr, "{:.1f}"); put(k + "_share", 100 * r["share"], sr, "{:.0f}"); put(k + "_n", r["n"], sr, "{:,}")
            put(k + "_vme", 100 * r["vme_rate"], sr, "{:.1f}")
        for r in R3["comparisons"]:
            if r["experiment"] != "E4": continue
            if r.get("model") is None:      # error-by-level contrasts (Proposed only; label carries the model)
                assert "Proposed" in r["label"]; cmp_keys(f"e4l_{r['split']}_{nm(r['a'])}_vs_{nm(r['b'])}", r)
            elif r["b"] == "CONF" and r.get("coverage") is not None:
                cmp_keys(f"e4c_{r['split']}_{nm(r['model'])}_{nm(r['a'])}_vs_{nm(r['b'])}_{int(round(100 * r['coverage']))}", r)
            else: cmp_keys(f"e4x_{r['split']}_{nm(r['model'])}_{nm(r['a'])}_vs_{nm(r['b'])}", r)
        # E5
        d5 = R3["E5_design"]; put("e5_alpha", d5["alpha"], sr, "{:.2f}"); put("e5_nominal", 100 * R3["E5_nominal"], sr, "{:.0f}")
        for sp_ in ("NOVEL", "TEMPORAL"):
            put(f"e5_matched_{sp_}", d5["n_pair_splits_matched"][sp_], sr, "{}"); put(f"e5_ps_{sp_}", d5["n_pair_splits"][sp_], sr, "{}"); put(f"e5_fallback_{sp_}", d5["sim_fallbacks"][sp_], sr, "{}")
        for r in R3["E5_means"]:
            k = f"e5m_{r['split']}_{nm(r['model'])}_{r['design']}_{r['variant']}_{r['metric']}"
            put(k, r["mean"], sr, "{:.3f}"); V[k + "_ci"] = f"{r['mean']:.3f} (95% CI {r['lo']:.3f}–{r['hi']:.3f})"; SRC[k + "_ci"] = sr
            V[k + "_pct"] = f"{100 * r['mean']:.0f}"; SRC[k + "_pct"] = sr
            V[k + "_n"] = str(r["n"]); SRC[k + "_n"] = sr
            if r.get("share_ge_085") is not None: put(k + "_share85", 100 * r["share_ge_085"], sr, "{:.0f}")
        for r in R3["comparisons"]:
            if r["experiment"] != "E5": continue
            if r["a"] in ("Proposed",): cmp_keys(f"e5cm_{r['split']}_{r['design']}_{r['metric']}", r)
            elif r["a"] == "mondrian": cmp_keys(f"e5cv_{r['split']}_{nm(r['model'])}_{r['metric']}", r)
            else: cmp_keys(f"e5c_{r['split']}_{nm(r['model'])}_{r['metric']}_{r['a']}_vs_{r['b']}", r)
        tv = [r["mean"] for r in R3["E5_means"] if r["split"] == "TEMPORAL" and r["variant"] == "mondrian" and r["metric"] == "cov_R"]
        put("e5_temporal_covR_min", min(tv), sr, "{:.3f}"); put("e5_temporal_covR_max", max(tv), sr, "{:.3f}")
        # E6
        d6 = R3["E6_design"]
        put("e6_n_pairs", d6["n_pairs"], sr, "{}"); put("e6_n_draws", d6["n_draws"], sr, "{:,}"); put("e6_mean_carriers", d6["mean_carriers"], sr, "{:.0f}"); put("e6_min_carriers", d6["min_carriers"], sr, "{}")
        put("e6_smallest_k", R3["E6_smallest_k_within_0.01"] if R3["E6_smallest_k_within_0.01"] is not None else "none of the tested k", sr, "{}")
        for r in R3["E6_means"]:
            k = f"e6m_{nm(r['model'])}_k{r['k']}_{r['metric']}"
            put(k, r["mean"], sr, "{:.3f}"); put(k + "_pct", 100 * r["mean"], sr, "{:.0f}"); put(k + "_pct1", 100 * r["mean"], sr, "{:.1f}")
            V[k + "_ci"] = f"{r['mean']:.3f} (95% CI {r['lo']:.3f}–{r['hi']:.3f})"; SRC[k + "_ci"] = sr
        for kk_, v_ in R3["E6_gain_by_k"].items(): put(f"e6gain_k{kk_}", v_["mean_gain"], sr, "{:+.3f}")
        for r in R3["comparisons"]:
            if r["experiment"] != "E6": continue
            if r.get("primary"): cmp_keys("e6_primary", r); put("e6_primary_mean_diff", r["mean_diff"], sr, "{:+.3f}")
            else: cmp_keys(f"e6c_{nm(r['b'])}_k{r['k']}", r)
    SC = pd.DataFrame(json.load(open(RES / "efficiency_benchmark.json"))["scaling"])
    for m in ["LR-A", "Proposed", "GBT-A"]:
        g = SC[SC.model == m].sort_values("n_train")
        put(f"scal_{m}_n_lo", int(g.n_train.iloc[0]), "efficiency_benchmark.json:scaling", "{:,}"); put(f"scal_{m}_n_hi", int(g.n_train.iloc[-1]), "efficiency_benchmark.json:scaling", "{:,}")
        put(f"scal_{m}_fit_lo", float(g.fit_s.iloc[0]), "efficiency_benchmark.json:scaling", "{:.2f}"); put(f"scal_{m}_fit_hi", float(g.fit_s.iloc[-1]), "efficiency_benchmark.json:scaling", "{:.2f}")
    a = SC[SC.model == "Proposed"].sort_values("n_train").fit_s.values / SC[SC.model == "LR-A"].sort_values("n_train").fit_s.values
    put("scal_ratio_min", float(a.min()), "efficiency_benchmark.json:scaling (Proposed/LR-A fit time)", "{:.0f}"); put("scal_ratio_max", float(a.max()), "efficiency_benchmark.json:scaling (Proposed/LR-A fit time)", "{:.0f}")
    return V, SRC

if __name__ == "__main__":
    v, s = build(); print(len(v), "keys")
    for k in list(v)[:15]: print(k, v[k])
