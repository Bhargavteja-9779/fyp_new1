"""Tables (CSV + Markdown) generated from results files only. No number is typed by hand."""
import json, pathlib
import numpy as np, pandas as pd

MODEL_ORDER = ["R1", "R1b", "R2", "LR-A", "RF-A", "GBT-A", "MLP-A", "LR-H", "GBT-MR", "Proposed"]
SPLIT_ORDER = ["RAND", "GROUP", "TEMPORAL", "NOVEL"]

def _md(df, floatfmt="{:.3f}"):
    cols = list(df.columns); out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(floatfmt.format(v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if (isinstance(v, float) and np.isnan(v)) else str(v)) for v in r) + " |")
    return "\n".join(out)

def _save(df, tdir, name, caption, floatfmt="{:.3f}"):
    df.to_csv(tdir / f"{name}.csv", index=False)
    (tdir / f"{name}.md").write_text(f"**{caption}**\n\n" + _md(df, floatfmt) + "\n")

def fmt_ci(m, lo, hi, nd=3):
    return f"{m:.{nd}f} ({lo:.{nd}f}-{hi:.{nd}f})"

def make_tables(out_dir, tdir, proc_dir="data/processed", log=print):
    out = pathlib.Path(out_dir); tdir = pathlib.Path(tdir); tdir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(out / "raw_results.csv")
    summ = pd.read_csv(out / "summary_by_split_model.csv")
    S = json.load(open(out / "statistics.json"))

    # ---- Table 1: dataset
    rows = []
    for org, g in df.groupby("org"):
        iso = pd.read_pickle(f"{proc_dir}/{org}.isolates.pkl.gz")
        lab = pd.read_pickle(f"{proc_dir}/{org}.labels.pkl.gz")
        pairs = g.drug.unique(); lp = lab[lab.drug.isin(pairs)]
        rows.append(dict(Species=org.replace("_", " "), Isolates=len(iso), Pairs=len(pairs), Labelled_calls=len(lp),
                         Resistant_fraction=float(lp.y.mean()), Year_min=int(np.nanmin(iso.year)), Year_median=float(np.nanmedian(iso.year)),
                         Year_max=int(np.nanmax(iso.year)), Frac_in_SNP_cluster=float((~iso.group.astype(str).str.startswith("SINGLETON")).mean())))
    t1 = pd.DataFrame(rows).sort_values("Pairs", ascending=False)
    tot = dict(Species="Total", Isolates=int(t1.Isolates.sum()), Pairs=int(t1.Pairs.sum()), Labelled_calls=int(t1.Labelled_calls.sum()))
    t1 = pd.concat([t1, pd.DataFrame([tot])], ignore_index=True)
    _save(t1, tdir, "table1_dataset", "Table 1. Data set: species, isolates, species-drug pairs and labelled phenotype calls (pairs fulfilling the pre-registered inclusion rule)")

    # ---- Table 2: main results (mean over pairs, BA with species-clustered 95% CI)
    def cell(split, model, metric):
        r = summ[(summ.split == split) & (summ.model == model) & (summ.metric == metric)]
        return fmt_ci(r["mean"].iloc[0], r.lo.iloc[0], r.hi.iloc[0]) if len(r) else ""
    rows = []
    for model in MODEL_ORDER:
        row = {"Model": model}
        for s in SPLIT_ORDER: row[f"BA {s}"] = cell(s, model, "ba")
        rows.append(row)
    _save(pd.DataFrame(rows), tdir, "table2_main_balanced_accuracy", "Table 2. Balanced accuracy (mean over species-drug pairs; species-clustered bootstrap 95% CI) by evaluation regime")
    for metric in ["mcc", "vme", "me", "auroc", "auprc", "brier", "ece", "f1_macro"]:
        rows = []
        for model in MODEL_ORDER:
            row = {"Model": model}
            for s in SPLIT_ORDER: row[metric.upper() + " " + s] = cell(s, model, metric)
            rows.append(row)
        _save(pd.DataFrame(rows), tdir, f"tableS_main_{metric}", f"Table S. {metric} by model and regime (mean over pairs; 95% species-clustered CI)")

    # ---- Table 3: confirmatory tests
    rows = []
    for r in S["confirmatory"]:
        rows.append({"Hypothesis": r["hypothesis"], "Regime": r["split"], "Comparison": f"Proposed vs {r['comparator']}", "Pairs": r["n"],
                     "Mean BA (Proposed)": r["mean_a"], "Mean BA (comparator)": r["mean_b"], "Mean diff": r["mean_diff"],
                     "HL diff": r.get("hl"), "HL 95% CI": (f"{r['hl_lo']:.3f} to {r['hl_hi']:.3f}" if r.get("hl_lo") is not None else ""),
                     "Wins/Ties/Losses": f"{r['wins']}/{r['ties']}/{r['losses']}", "Rank-biserial": r.get("rank_biserial"),
                     "p (Wilcoxon)": r.get("wilcoxon_p"), "p (Holm)": r.get("wilcoxon_p_holm")})
    _save(pd.DataFrame(rows), tdir, "table3_confirmatory", "Table 3. Pre-registered confirmatory comparisons (Holm-adjusted within the family of six)", "{:.4g}")
    rows = []
    for r in S["confirmatory_one_pair_per_class"]:
        rows.append({"Hypothesis": r["hypothesis"], "Comparison": f"Proposed vs {r['comparator']}", "Pairs": r["n"], "Mean diff": r["mean_diff"],
                     "HL diff": r.get("hl"), "HL 95% CI": (f"{r['hl_lo']:.3f} to {r['hl_hi']:.3f}" if r.get("hl_lo") is not None else ""),
                     "p (Wilcoxon)": r.get("wilcoxon_p"), "p (Holm)": r.get("wilcoxon_p_holm")})
    _save(pd.DataFrame(rows), tdir, "tableS_confirmatory_one_pair_per_class", "Table S. Sensitivity analysis: one pair per species x drug class", "{:.4g}")
    _save(pd.DataFrame(S["H3_equivalence"]), tdir, "tableS_H3_equivalence", "Table S. Equivalence tests (margin +-0.02 BA) on random and cluster-disjoint splits", "{:.4g}")
    h4 = [dict(model=k, **v) for k, v in S["H4_novelty_flag_temporal"].items()]
    _save(pd.DataFrame(h4), tdir, "tableS_H4_novelty_flag", "Table S. Error rate of isolates with / without an unseen resistance element (temporal split; CMH)", "{:.4g}")

    # ---- Table 4: ablation
    abl = pd.DataFrame(S["ablation"]); abl = abl[abl.ref == "Proposed"] if len(abl) else abl
    rows = []
    names = {"LR-A": "Alleles only (LR-A)", "LR-H": "Hierarchy+attributes only (LR-H)", "LR-Honly": "Hierarchy only", "LR-AH": "Alleles+hierarchy",
             "LR-AK": "Alleles+attributes", "LR-MR": "All levels, no masking", "Proposed-noH": "Proposed without hierarchy", "Proposed-noK": "Proposed without attributes",
             "Proposed-K1": "Proposed, K=1 (no replication)", "Proposed-p0.1": "Proposed, p=0.1", "Proposed-p0.5": "Proposed, p=0.5", "Proposed-p0.7": "Proposed, p=0.7",
             "GBT-MR": "GBT on all levels"}
    d_all = df.copy()
    for m in ["Proposed", "LR-A", "LR-H", "LR-Honly", "LR-AH", "LR-AK", "LR-MR", "Proposed-noH", "Proposed-noK", "Proposed-K1", "Proposed-p0.1", "Proposed-p0.5", "Proposed-p0.7", "GBT-MR"]:
        row = {"Variant": names.get(m, m)}
        for s in ["GROUP", "TEMPORAL", "NOVEL"]:
            r = summ[(summ.split == s) & (summ.model == m) & (summ.metric == "ba")]
            row[f"BA {s}"] = fmt_ci(r["mean"].iloc[0], r.lo.iloc[0], r.hi.iloc[0]) if len(r) else ""
        rows.append(row)
    _save(pd.DataFrame(rows), tdir, "table4_ablation", "Table 4. Ablation of the proposed components (mean BA over pairs, 95% species-clustered CI)")
    if len(abl):
        a = abl[["split", "model", "n", "mean_diff", "hl", "hl_lo", "hl_hi", "wins", "ties", "losses", "wilcoxon_p", "wilcoxon_p_bh"]].copy()
        _save(a, tdir, "tableS_ablation_paired_vs_proposed", "Table S. Ablation variants vs Proposed: paired differences (variant minus Proposed), BH-adjusted p (exploratory)", "{:.4g}")

    # ---- Table 5: robustness
    rp = out / "raw_robustness.csv"
    if rp.exists():
        rb = pd.read_csv(rp)
        base = df[df.split.isin(["GROUP", "TEMPORAL"])].groupby(["org", "drug", "split", "model"], as_index=False).ba.mean()
        rows = []
        for (exp, lvl, split, model), g in rb.groupby(["experiment", "level", "split", "model"]):
            p = g.groupby(["org", "drug"]).ba.mean()
            rows.append(dict(experiment=exp, level=lvl, split=split, model=model, n_pairs=len(p), ba_mean=p.mean(), ba_median=p.median()))
        r = pd.DataFrame(rows); r.to_csv(tdir / "tableS_robustness_long.csv", index=False)
        ref = base.groupby(["split", "model"]).ba.mean().rename("ba_unperturbed_all_pairs").reset_index()
        r = r.merge(ref, on=["split", "model"], how="left")
        _save(r[r.split.isin(["GROUP", "TEMPORAL"])], tdir, "table5_robustness", "Table 5. Robustness: balanced accuracy under perturbation (mean over pairs; last column = unperturbed full-protocol reference)")
    # ---- C sensitivity + per-species gains + leakage audit + error taxonomy
    if "C_sensitivity" in S:
        c = pd.DataFrame(S["C_sensitivity"])[["split", "kind", "C", "n", "mean_a", "mean_b", "mean_diff", "hl", "hl_lo", "hl_hi", "wins", "ties", "losses", "wilcoxon_p"]]
        c = c.rename(columns={"mean_a": "mean BA (Proposed)", "mean_b": "mean BA (LR-A)"})
        _save(c, tdir, "tableS_C_sensitivity", "Table S. Sensitivity to the L2 regularisation strength C (post hoc): Proposed vs allele-only LR-A at the same C, and Proposed(C=1) vs the best-C LR-A", "{:.4g}")
    if "per_species_gain_vs_LR-A" in S:
        _save(pd.DataFrame(S["per_species_gain_vs_LR-A"]), tdir, "tableS_per_species_gain", "Table S. Per-species mean gain in balanced accuracy, Proposed minus LR-A", "{:.4f}")
    if (out / "leakage_audit.json").exists():
        la = json.load(open(out / "leakage_audit.json"))["residual_dependence"]
        _save(pd.DataFrame([dict(split=k, **v) for k, v in la.items()]), tdir, "tableS_leakage_audit", "Table S. Residual train-test dependence by evaluation regime (share of test isolates with a same-SNP-cluster isolate or an identical allele-level genotype in the training set)", "{:.3f}")
    if (out / "error_taxonomy.csv").exists():
        _save(pd.read_csv(out / "error_taxonomy.csv"), tdir, "tableS_error_taxonomy", "Table S. Error taxonomy (pooled over pairs; classes are mutually exclusive, priority: unseen element > catalogue mechanism present > none)", "{:.4f}")
        _save(pd.read_csv(out / "flag_triage.csv").query("level == 'pooled'").drop(columns=["org", "drug"]), tdir, "tableS_flag_triage", "Table S. Unseen-element flag as a triage rule: workload (share flagged) vs share of errors captured", "{:.4f}")
    # ---- per-pair results (supplement)
    pp = df.groupby(["org", "drug", "split", "model"], as_index=False)[["ba", "vme", "me", "mcc"]].mean()
    pp.to_csv(tdir / "tableS_per_pair_results.csv", index=False)
    log("tables written to", tdir)
