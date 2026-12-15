"""Pre-registered statistical analysis (PROTOCOL.md section 7). Reads raw_results.csv / predictions.parquet and writes
metrics.json and statistics.json plus tidy CSV summaries.  Every number in the manuscript is read from these files."""
import json, pathlib
import numpy as np, pandas as pd, yaml
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable

RNG_SEED = 20261215
N_BOOT = 10000
MARGIN = 0.02
CONF = [("NOVEL", "H1"), ("TEMPORAL", "H2")]
CONF_COMPARATORS = ["LR-A", "GBT-A", "R1"]

# ---------------------------------------------------------------- aggregation
def pair_table(df, split, metric="ba", models=None):
    """pair-level mean of `metric` (mean over seeds, then over split replicates) -> DataFrame(index=(org,drug), columns=model)."""
    d = df[df.split == split]
    if models is not None: d = d[d.model.isin(models)]
    d = d.groupby(["org", "drug", "split_id", "model"], as_index=False)[metric].mean()
    d = d.groupby(["org", "drug", "model"], as_index=False)[metric].mean()
    return d.pivot(index=["org", "drug"], columns="model", values=metric)

def _walsh_median(d):
    i, j = np.triu_indices(len(d)); return float(np.median((d[i] + d[j]) / 2))

def hodges_lehmann_ci(d, species, n_boot=N_BOOT, seed=RNG_SEED):
    """HL median difference; two-stage bootstrap (species, then pairs within species) 95% percentile CI."""
    d = np.asarray(d, float); species = np.asarray(species)
    hl = _walsh_median(d)
    rng = np.random.default_rng(seed)
    uniq = np.unique(species); idx_by = {s: np.where(species == s)[0] for s in uniq}
    out = np.empty(n_boot)
    for b in range(n_boot):
        ss = rng.choice(uniq, len(uniq), replace=True)
        pick = np.concatenate([rng.choice(idx_by[s], len(idx_by[s]), replace=True) for s in ss])
        x = d[pick]
        # exact Walsh median on large samples is slow; sub-sample pairs deterministically when n is big
        out[b] = _walsh_median(x)
    return hl, float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))

def rank_biserial(d):
    d = np.asarray(d, float); d = d[d != 0]
    if len(d) == 0: return np.nan
    r = stats.rankdata(np.abs(d)); wp, wm = r[d > 0].sum(), r[d < 0].sum()
    return float((wp - wm) / (wp + wm))

def paired_compare(a, b, species, label="", n_boot=N_BOOT):
    """a, b: Series indexed by pair. Returns dict with n, medians, wilcoxon p, rank-biserial, HL (+CI), win/tie/loss."""
    m = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    d = (m.a - m.b).values; sp = np.array([species[i] for i in m.index])
    out = dict(label=label, n=int(len(d)), mean_a=float(m.a.mean()), mean_b=float(m.b.mean()), mean_diff=float(d.mean()),
               median_diff=float(np.median(d)), wins=int((d > 0).sum()), ties=int((d == 0).sum()), losses=int((d < 0).sum()))
    if len(d) >= 5 and (d != 0).any():
        w = stats.wilcoxon(d, zero_method="wilcox", alternative="two-sided", method="auto")
        out.update(wilcoxon_p=float(w.pvalue), rank_biserial=rank_biserial(d))
        hl, lo, hi = hodges_lehmann_ci(d, sp, n_boot=n_boot)
        out.update(hl=hl, hl_lo=lo, hl_hi=hi)
        # unclustered percentile bootstrap of the mean difference as a robustness companion
        rng = np.random.default_rng(RNG_SEED + 1)
        bm = rng.choice(d, (2000, len(d)), replace=True).mean(1)
        out.update(mean_diff_lo=float(np.percentile(bm, 2.5)), mean_diff_hi=float(np.percentile(bm, 97.5)))
    else:
        out.update(wilcoxon_p=np.nan, rank_biserial=np.nan, hl=np.nan, hl_lo=np.nan, hl_hi=np.nan)
    return out

def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); m = len(p); adj = np.empty(m); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i]); adj[i] = min(1.0, run)
    return adj

def bh(pvals):
    p = np.asarray(pvals, float); m = len(p); order = np.argsort(p)[::-1]; adj = np.empty(m); prev = 1.0
    for k, i in enumerate(order):
        rank = m - k; prev = min(prev, p[i] * m / rank); adj[i] = prev
    return adj

def tost_wilcoxon(d, margin=MARGIN):
    """Two one-sided Wilcoxon signed-rank tests on differences: H0a: median <= -margin ; H0b: median >= +margin."""
    d = np.asarray(d, float)
    p_low = stats.wilcoxon(d + margin, alternative="greater", zero_method="wilcox", method="auto").pvalue
    p_up = stats.wilcoxon(d - margin, alternative="less", zero_method="wilcox", method="auto").pvalue
    return float(max(p_low, p_up)), float(p_low), float(p_up)

# ---------------------------------------------------------------- confidence intervals for summaries
def cluster_boot_mean(vals, species, n_boot=2000, seed=RNG_SEED):
    vals = np.asarray(vals, float); species = np.asarray(species); ok = ~np.isnan(vals); vals, species = vals[ok], species[ok]
    rng = np.random.default_rng(seed); uniq = np.unique(species); idx_by = {s: np.where(species == s)[0] for s in uniq}
    out = np.empty(n_boot)
    for b in range(n_boot):
        ss = rng.choice(uniq, len(uniq), replace=True)
        pick = np.concatenate([rng.choice(idx_by[s], len(idx_by[s]), replace=True) for s in ss])
        out[b] = vals[pick].mean()
    return float(vals.mean()), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), int(len(vals))

def _clean(o):
    """Make JSON-safe: numpy -> python, NaN/inf -> None."""
    if isinstance(o, dict): return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.bool_): return bool(o)
    return o

# ---------------------------------------------------------------- main
def run_statistics(cfg, out_dir, log=print):
    out = pathlib.Path(out_dir)
    df = pd.read_csv(out / "raw_results.csv")
    classes = yaml.safe_load(open(pathlib.Path(__file__).resolve().parents[2] / "config" / "drug_classes.yaml"))
    drug2cls = {d: c for c, ds in classes.items() for d in ds}
    species_of = {(o, d): o for o, d in df[["org", "drug"]].drop_duplicates().itertuples(index=False)}
    S = {}      # statistics.json
    M = {}      # metrics.json

    # --- headline metrics per split x model: mean over pairs with clustered CI
    metrics = ["ba", "mcc", "f1_macro", "auroc", "auprc", "vme", "me", "brier", "ece"]
    summary_rows = []
    for split in sorted(df.split.unique()):
        for metric in metrics:
            pt = pair_table(df, split, metric)
            for model in pt.columns:
                v = pt[model].dropna()
                if len(v) == 0: continue
                m, lo, hi, n = cluster_boot_mean(v.values, [i[0] for i in v.index])
                summary_rows.append(dict(split=split, model=model, metric=metric, mean=m, lo=lo, hi=hi, n_pairs=n,
                                         median=float(v.median())))
    summ = pd.DataFrame(summary_rows); summ.to_csv(out / "summary_by_split_model.csv", index=False)
    M["summary"] = summ.to_dict("records")
    M["n_pairs"] = int(df[["org", "drug"]].drop_duplicates().shape[0])
    M["n_rows"] = int(len(df))
    M["pairs_per_species"] = df[["org", "drug"]].drop_duplicates().groupby("org").size().to_dict()

    # --- confirmatory family H1/H2 (Proposed vs LR-A, GBT-A, R1)
    conf = []
    for split, hyp in CONF:
        pt = pair_table(df, split, "ba")
        for comp in CONF_COMPARATORS:
            if comp not in pt.columns or "Proposed" not in pt.columns: continue
            r = paired_compare(pt["Proposed"], pt[comp], species_of, label=f"{hyp}: Proposed vs {comp} [{split}]")
            r.update(split=split, hypothesis=hyp, comparator=comp)
            conf.append(r)
    adj = holm([r["wilcoxon_p"] for r in conf]) if conf else []
    for r, a in zip(conf, adj): r["wilcoxon_p_holm"] = float(a); r["significant_holm_0.05"] = bool(a < 0.05)
    S["confirmatory"] = conf

    # --- one pair per (species, drug class) sensitivity
    npair = df.groupby(["org", "drug"]).apply(lambda g: (g.n_train + g.n_test).max(), include_groups=False)
    keep = (npair.reset_index(name="n").assign(cls=lambda t: t.drug.map(drug2cls))
            .sort_values(["org", "cls", "n", "drug"], ascending=[True, True, False, True]).groupby(["org", "cls"]).head(1))
    keep_idx = set(zip(keep.org, keep.drug))
    sens = []
    for split, hyp in CONF:
        pt = pair_table(df, split, "ba"); pt = pt[[i in keep_idx for i in pt.index]]
        for comp in CONF_COMPARATORS:
            if comp not in pt.columns: continue
            r = paired_compare(pt["Proposed"], pt[comp], species_of, label=f"{hyp} sens(one-pair-per-class): Proposed vs {comp}")
            r.update(split=split, hypothesis=hyp, comparator=comp); sens.append(r)
    adj = holm([r["wilcoxon_p"] for r in sens]) if sens else []
    for r, a in zip(sens, adj): r["wilcoxon_p_holm"] = float(a)
    S["confirmatory_one_pair_per_class"] = sens; S["n_pairs_one_per_class"] = len(keep_idx)

    # --- H3 equivalence on RAND and GROUP
    h3 = []
    for split in ["RAND", "GROUP"]:
        pt = pair_table(df, split, "ba")
        if "Proposed" not in pt.columns: continue
        d = (pt["Proposed"] - pt["LR-A"]).dropna(); sp = np.array([i[0] for i in d.index])
        p, pl, pu = tost_wilcoxon(d.values); hl, lo, hi = hodges_lehmann_ci(d.values, sp)
        h3.append(dict(split=split, n=int(len(d)), mean_diff=float(d.mean()), hl=hl, hl_lo=lo, hl_hi=hi, tost_p=p, p_lower=pl, p_upper=pu,
                       equivalent=bool(p < 0.05), margin=MARGIN, ci_within_margin=bool(lo > -MARGIN and hi < MARGIN)))
    S["H3_equivalence"] = h3

    # --- H4 novelty-flag: Cochran-Mantel-Haenszel over pairs (temporal split)
    h4 = {}
    for model in ["Proposed", "LR-A", "GBT-A"]:
        d = df[(df.split == "TEMPORAL") & (df.model == model) & (df.seed == 0)]
        tabs = []; flagged_n = unflagged_n = fe = ue = 0
        for _, r in d.iterrows():
            nf = r.nov_tp + r.nov_fp + r.nov_tn + r.nov_fn; ns = r.seen_tp + r.seen_fp + r.seen_tn + r.seen_fn
            if nf == 0 or ns == 0: continue
            ef = r.nov_fp + r.nov_fn; es = r.seen_fp + r.seen_fn
            tabs.append(np.array([[ef, nf - ef], [es, ns - es]], float))
            flagged_n += nf; unflagged_n += ns; fe += ef; ue += es
        if len(tabs) >= 2:
            st = StratifiedTable([t + 0.0 for t in tabs])  # no continuity patch; zero cells handled by the estimator
            tst = st.test_null_odds(correction=False)
            lo, hi = st.oddsratio_pooled_confint()
            h4[model] = dict(n_strata=len(tabs), flagged=int(flagged_n), unflagged=int(unflagged_n), err_rate_flagged=fe / flagged_n,
                             err_rate_unflagged=ue / unflagged_n, pooled_or=float(st.oddsratio_pooled), or_lo=float(lo), or_hi=float(hi),
                             cmh_stat=float(tst.statistic), cmh_p=float(tst.pvalue),
                             breslow_day_p=float(st.test_equal_odds(adjust=True).pvalue))
    S["H4_novelty_flag_temporal"] = h4

    # --- H5 descriptive: Proposed vs best allele-level learner (chosen by mean BA on the same split) and R1
    h5 = {}
    for split in ["TEMPORAL", "NOVEL"]:
        pt = pair_table(df, split, "ba")
        cand = [m for m in ["LR-A", "RF-A", "GBT-A", "MLP-A"] if m in pt.columns]
        best = max(cand, key=lambda m: pt[m].mean())
        h5[split] = dict(best_allele_learner=best,
                         vs_best=paired_compare(pt["Proposed"], pt[best], species_of, label=f"Proposed vs best allele-level ({best})"),
                         vs_R1=paired_compare(pt["Proposed"], pt["R1"], species_of, label="Proposed vs R1") if "R1" in pt.columns else None,
                         vs_R2=paired_compare(pt["Proposed"], pt["R2"], species_of, label="Proposed vs R2") if "R2" in pt.columns else None,
                         vs_R1b=paired_compare(pt["Proposed"], pt["R1b"], species_of, label="Proposed vs R1b (post hoc)") if "R1b" in pt.columns else None)
    S["H5_descriptive"] = h5

    # --- exploratory: all main models vs LR-A in every split (unadjusted -> BH within split)
    expl = []
    for split in sorted(df.split.unique()):
        pt = pair_table(df, split, "ba")
        rows = []
        for model in pt.columns:
            if model == "LR-A": continue
            r = paired_compare(pt[model], pt["LR-A"], species_of, label=f"{model} vs LR-A [{split}]", n_boot=2000); r.update(split=split, model=model); rows.append(r)
        ps = [r["wilcoxon_p"] for r in rows]
        if rows and not np.all(np.isnan(ps)):
            for r, a in zip(rows, bh(np.nan_to_num(ps, nan=1.0))): r["wilcoxon_p_bh"] = float(a)
        expl += rows
    S["exploratory_vs_LR-A"] = expl

    # --- carrier-subset recall in NOVEL (pooled over draws per pair)
    nov = df[df.split == "NOVEL"]
    cr = nov.groupby(["org", "drug", "model"], as_index=False)[["car_tp", "car_fn", "car_tn", "car_fp"]].sum()
    cr["carrier_recall"] = cr.car_tp / (cr.car_tp + cr.car_fn)
    cr["carrier_spec"] = cr.car_tn / (cr.car_tn + cr.car_fp)
    cr.to_csv(out / "novel_carrier_subset.csv", index=False)
    M["novel_carrier_recall_mean"] = {m: float(g.carrier_recall.mean()) for m, g in cr.groupby("model")}

    # --- efficiency
    eff = df.groupby("model").agg(fit_s_mean=("fit_s", "mean"), fit_s_median=("fit_s", "median"), pred_s_mean=("pred_s", "mean"),
                                  n_params_median=("n_params", "median"), n_feat_median=("n_feat", "median")).reset_index()
    eff.to_csv(out / "efficiency.csv", index=False); M["efficiency"] = eff.to_dict("records")

    # --- per-pair McNemar on pooled stored predictions (exploratory)
    pp = out / "predictions.parquet"
    if pp.exists():
        pred = pd.read_parquet(pp); mc = []
        for split in ["TEMPORAL", "NOVEL"]:
            for comp in ["LR-A", "GBT-A", "R1"]:
                rows = []
                for (org, drug), g in pred[pred.split == split].groupby(["org", "drug"]):
                    a = g[(g.model == "Proposed") & (g.seed == 0)].set_index(["split_id", "target_acc"])
                    b = g[(g.model == comp) & (g.seed == 0)].set_index(["split_id", "target_acc"])
                    j = a.join(b, lsuffix="_a", rsuffix="_b", how="inner")
                    if len(j) == 0: continue
                    ca = (j.pred_a == j.y_a); cb = (j.pred_b == j.y_b)
                    n10 = int((ca & ~cb).sum()); n01 = int((~ca & cb).sum())
                    p = stats.binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 > 0 else 1.0
                    rows.append(dict(org=org, drug=drug, split=split, comparator=comp, n=len(j), prop_only_correct=n10, comp_only_correct=n01, p=float(p)))
                if rows:
                    q = bh([r["p"] for r in rows])
                    for r, a in zip(rows, q): r["p_bh"] = float(a)
                    mc += rows
        pd.DataFrame(mc).to_csv(out / "mcnemar_pairs.csv", index=False)
        if mc:
            t = pd.DataFrame(mc)
            S["mcnemar_summary"] = [dict(split=s, comparator=c, n_pairs=int(len(g)), proposed_sig_better=int(((g.p_bh < .05) & (g.prop_only_correct > g.comp_only_correct)).sum()),
                                         comparator_sig_better=int(((g.p_bh < .05) & (g.prop_only_correct < g.comp_only_correct)).sum()))
                                    for (s, c), g in t.groupby(["split", "comparator"])]

    # --- regularisation-strength sensitivity (post hoc, exploratory; DEVIATIONS D3.3)
    cs = []
    has_C = bool(df.model.isin(["Proposed-C0.1"]).any())          # the regularisation sweep is a separate stage ("sens"); absent in quick mode
    for split in (["GROUP", "TEMPORAL", "NOVEL"] if has_C else []):
        pt = pair_table(df, split, "ba")
        for c in ["0.1", "0.3", "1", "3", "10"]:
            sfx = "" if c == "1" else f"-C{c}"
            a = pt["Proposed" if c == "1" else f"Proposed-C{c}"]; b = pt["LR-A" if c == "1" else f"LR-A-C{c}"]; h = pt["LR-H" if c == "1" else f"LR-H-C{c}"]
            r = paired_compare(a, b, species_of, label=f"Proposed vs LR-A at C={c} [{split}]", n_boot=2000); r.update(split=split, C=float(c), mean_LR_H=float(h.mean()), kind="Proposed_vs_LR-A"); cs.append(r)
        best = max(["0.1", "0.3", "1", "3", "10"], key=lambda c: pt["LR-A" if c == "1" else f"LR-A-C{c}"].mean())
        r = paired_compare(pt["Proposed"], pt["LR-A" if best == "1" else f"LR-A-C{best}"], species_of, label=f"Proposed(C=1) vs best-C LR-A (C={best}) [{split}]", n_boot=2000)
        r.update(split=split, C=float(best), kind="Proposed_C1_vs_bestC_LR-A"); cs.append(r)
    S["C_sensitivity"] = cs

    # --- per-species view of the confirmatory contrast (descriptive)
    ps = []
    for split in ["NOVEL", "TEMPORAL"]:
        pt = pair_table(df, split, "ba"); d = (pt["Proposed"] - pt["LR-A"]).dropna()
        for o, g in d.groupby(level=0):
            ps.append(dict(split=split, org=o, n_pairs=int(len(g)), mean_gain=float(g.mean()), median_gain=float(g.median()), n_positive=int((g > 0).sum()), n_negative=int((g < 0).sum())))
    S["per_species_gain_vs_LR-A"] = ps

    # --- sensitivity: random-intercept model (species) for the confirmatory contrasts
    import statsmodels.formula.api as smf, warnings
    me = []
    for split, hyp in CONF:
        pt = pair_table(df, split, "ba")
        for comp in CONF_COMPARATORS:
            if comp not in pt.columns: continue
            d = (pt["Proposed"] - pt[comp]).dropna(); dd = pd.DataFrame(dict(d=d.values, sp=[i[0] for i in d.index]))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = smf.mixedlm("d ~ 1", dd, groups=dd["sp"]).fit(reml=True)
            ci = m.conf_int().loc["Intercept"]
            me.append(dict(hypothesis=hyp, split=split, comparator=comp, n=int(len(dd)), n_species=int(dd.sp.nunique()), estimate=float(m.params["Intercept"]),
                           lo=float(ci[0]), hi=float(ci[1]), p=float(m.pvalues["Intercept"]), species_var=float(m.cov_re.iloc[0, 0])))
    S["mixed_effects_sensitivity"] = me

    # --- ablation (exploratory)
    abl_models = [m for m in df.model.unique() if (m.startswith("LR-") or m.startswith("Proposed")) and "-C" not in m]
    abl = []
    for split in ["GROUP", "TEMPORAL", "NOVEL"]:
        pt = pair_table(df, split, "ba")
        for m in pt.columns:
            if m not in abl_models + ["GBT-MR", "R1", "R1b"]: continue
            for ref in ["LR-A", "Proposed"]:
                if m == ref: continue
                r = paired_compare(pt[m], pt[ref], species_of, label=f"{m} vs {ref} [{split}]", n_boot=2000); r.update(split=split, model=m, ref=ref); abl.append(r)
    for split in ["GROUP", "TEMPORAL", "NOVEL"]:
        sel = [r for r in abl if r["split"] == split]
        ps = np.nan_to_num([r["wilcoxon_p"] for r in sel], nan=1.0)
        if len(sel):
            for r, a in zip(sel, bh(ps)): r["wilcoxon_p_bh"] = float(a)
    S["ablation"] = abl

    json.dump(_clean(S), open(out / "statistics.json", "w"), indent=1, allow_nan=False)
    json.dump(_clean(M), open(out / "metrics.json", "w"), indent=1, allow_nan=False)
    log("statistics written:", len(conf), "confirmatory tests;", len(abl), "ablation comparisons")
    return S, M
