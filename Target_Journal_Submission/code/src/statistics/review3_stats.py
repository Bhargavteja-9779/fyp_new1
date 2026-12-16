"""Statistics for the novelty extension E4-E6 (experiments/DEVIATIONS.md D7).  Same machinery as the main analysis: pair-level values, paired Hodges-Lehmann
difference with the two-stage species-clustered bootstrap, Wilcoxon signed-rank test.  Primary contrasts are Holm-corrected within their family
(E4: 2, E5: 2, E6: 1); everything else is exploratory and Benjamini-Hochberg adjusted over the whole file.  Writes review3_stats.json and tidy CSVs."""
import json, pathlib
import numpy as np, pandas as pd
from scipy import stats as sps
from .analyze import paired_compare, holm, bh, cluster_boot_mean, _clean

COVERAGES = (0.9, 0.8)
WEIGHTS = (0.25, 0.5, 1.0, 2.0)          # weight lambda on the novelty level in COMB = CONF + lambda * LEVEL; lambda = 0.5 (= CONF + LEVEL/2) is the pre-specified primary
PRIMARY_L = 0.5
N_RAND = 20
SEL_MODELS = ["Proposed", "LR-A", "GBT-A"]
N_BOOT_PRIMARY, N_BOOT = 10000, 2000

# ------------------------------------------------------------------ E4: selective prediction
def _ber(y, pred):
    if len(y) == 0 or y.min() == y.max(): return np.nan
    tpr = (pred[y == 1] == 1).mean(); tnr = (pred[y == 0] == 0).mean()
    return float(1 - (tpr + tnr) / 2)

def _abstain_mask(u, rng, frac):
    """Abstain on the ceil(frac * n) isolates with the highest uncertainty; ties are broken by a seeded random key."""
    n = len(u); k = int(np.ceil(frac * n)); order = np.lexsort((rng.random(n), -u))     # highest u first
    m = np.zeros(n, bool); m[order[:k]] = True; return m

def selective_group(y, prob, pred, level, level_rel, seed):
    """All abstention rules for one pair-split; returns a list of dict rows."""
    rng = np.random.default_rng(seed); conf = 1 - np.abs(2 * prob - 1); rows = []
    rules = {"CONF": conf, "LEVEL": level.astype(float), "LEVEL_REL": level_rel.astype(float)}
    for w in WEIGHTS: rules[f"COMB_l{w:g}"] = conf + w * level
    rules["COMB_REL"] = conf + PRIMARY_L * level_rel
    err = (pred != y); vme = (y == 1) & (pred == 0); n_err, n_vme = int(err.sum()), int(vme.sum())
    for cov in COVERAGES:
        frac = 1 - cov
        for name, u in rules.items():
            ab = _abstain_mask(u, np.random.default_rng(seed + 17), frac)
            rows.append(dict(rule=name, coverage=cov, ber=_ber(y[~ab], pred[~ab]), err=float(err[~ab].mean()) if (~ab).any() else np.nan,
                             cap_err=float(err[ab].sum() / n_err) if n_err else np.nan, cap_vme=float(vme[ab].sum() / n_vme) if n_vme else np.nan))
        b = np.empty(N_RAND); e = np.empty(N_RAND); ce = np.empty(N_RAND); cv = np.empty(N_RAND)
        for r in range(N_RAND):
            ab = _abstain_mask(np.zeros(len(y)), np.random.default_rng(seed + 1000 + r), frac)
            b[r] = _ber(y[~ab], pred[~ab]); e[r] = err[~ab].mean() if (~ab).any() else np.nan
            ce[r] = err[ab].sum() / n_err if n_err else np.nan; cv[r] = vme[ab].sum() / n_vme if n_vme else np.nan
        rows.append(dict(rule="RAND", coverage=cov, ber=float(np.nanmean(b)) if np.isfinite(b).any() else np.nan, err=float(np.nanmean(e)),
                         cap_err=float(np.nanmean(ce)) if np.isfinite(ce).any() else np.nan, cap_vme=float(np.nanmean(cv)) if np.isfinite(cv).any() else np.nan))
    rows.append(dict(rule="NONE", coverage=1.0, ber=_ber(y, pred), err=float(err.mean()), cap_err=0.0, cap_vme=0.0))
    return rows

def run_e4(out, species_of, R, comps, primary):
    pred = pd.read_parquet(out / "predictions.parquet"); lv = pd.read_parquet(out / "novelty_levels.parquet")
    pred = pred[(pred.seed == 0) & pred.model.isin(SEL_MODELS) & pred.split.isin(["TEMPORAL", "NOVEL"])]
    keys = ["org", "drug", "split", "split_id", "target_acc"]
    d = pred.merge(lv, on=keys, how="left", validate="many_to_one")
    assert d.level.notna().all(), "predictions without a novelty level"
    mism = int(((d["flag"] > 0) != (d["level"] > 0)).sum()); R["E4_check_flag_vs_level_mismatches"] = mism
    assert mism == 0, f"novelty level disagrees with the saved flag for {mism} predictions"
    # --- error by level (pooled), Proposed / LR-A / GBT-A
    byl = []
    for (split, model), g in d.groupby(["split", "model"]):
        for l, gg in g.groupby("level"):
            e = (gg.y.values != gg.pred.values); pos = gg.y.values == 1
            byl.append(dict(split=split, model=model, level=int(l), n=int(len(gg)), share=float(len(gg) / len(g)), error=float(e.mean()),
                            vme_rate=float(((gg.pred.values == 0) & pos).sum() / pos.sum()) if pos.sum() else None, n_resistant=int(pos.sum()),
                            me_rate=float(((gg.pred.values == 1) & ~pos).sum() / (~pos).sum()) if (~pos).sum() else None))
    R["E4_error_by_level"] = byl
    # --- pair-level paired tests of error across levels (pairs with >= 10 isolates at both levels), Proposed
    trend = []
    for split in ["TEMPORAL", "NOVEL"]:
        g = d[(d.split == split) & (d.model == "Proposed")]
        t = g.assign(err=(g.y != g.pred).astype(float)).groupby(["org", "drug", "level"]).err.agg(["mean", "size"]).unstack("level")
        for a_, b_ in [(2, 1), (1, 0)]:
            ok = (t[("size", a_)] >= 10) & (t[("size", b_)] >= 10); x, z = t.loc[ok, ("mean", a_)], t.loc[ok, ("mean", b_)]
            r = paired_compare(x, z, species_of, label=f"E4 error level {a_} vs {b_} [{split}, Proposed]", n_boot=N_BOOT); r.update(experiment="E4", split=split, a=f"level{a_}", b=f"level{b_}"); comps.append(r)
    # --- selective prediction rules per pair-split, then pair level
    rows = []
    for (org, drug, split, sid, model), g in d.groupby(["org", "drug", "split", "split_id", "model"], sort=True):
        seed = 7000 + (zlib_crc(f"{org}{drug}{split}{sid}{model}") % 100000)
        for r in selective_group(g.y.values, g.prob.values.astype(float), g.pred.values, g.level.values, g.level_rel.values, seed):
            r.update(org=org, drug=drug, split=split, split_id=sid, model=model); rows.append(r)
    sel = pd.DataFrame(rows); sel.to_csv(out / "selective_by_split.csv", index=False)
    pp = sel.groupby(["split", "model", "rule", "coverage", "org", "drug"], as_index=False)[["ber", "err", "cap_err", "cap_vme"]].mean()
    pp.to_csv(out / "selective_by_pair.csv", index=False)
    means = []
    for (split, model, rule, cov), g in pp.groupby(["split", "model", "rule", "coverage"]):
        v = g.set_index(["org", "drug"])
        for metric in ["ber", "err", "cap_err", "cap_vme"]:
            x = v[metric].dropna()
            if len(x) == 0: continue
            m, lo, hi, n = cluster_boot_mean(x.values, [i[0] for i in x.index], n_boot=N_BOOT)
            means.append(dict(split=split, model=model, rule=rule, coverage=float(cov), metric=metric, mean=m, lo=lo, hi=hi, n=n))
    R["E4_selective_means"] = means
    def tab(split, model, rule, cov, metric="ber"):
        g = pp[(pp.split == split) & (pp.model == model) & (pp.rule == rule) & (pp.coverage == cov)].set_index(["org", "drug"])[metric]; return g
    for split in ["TEMPORAL", "NOVEL"]:
        for model in SEL_MODELS:
            for cov in COVERAGES:
                for rule in ["COMB_l0.5", "LEVEL", "RAND", "COMB_REL", "LEVEL_REL", "COMB_l0.25", "COMB_l1", "COMB_l2"]:
                    if rule == "COMB_l0.5" and model == "Proposed" and cov == 0.9:
                        r = paired_compare(tab(split, model, rule, cov), tab(split, model, "CONF", cov), species_of, label=f"E4 PRIMARY {rule} vs CONF [{split}, {model}, cov {cov}]", n_boot=N_BOOT_PRIMARY)
                        r.update(experiment="E4", split=split, a=rule, b="CONF", model=model, coverage=cov, primary=True); comps.append(r); primary.setdefault("E4", []).append(len(comps) - 1); continue
                    r = paired_compare(tab(split, model, rule, cov), tab(split, model, "CONF", cov), species_of, label=f"E4 {rule} vs CONF [{split}, {model}, cov {cov}]", n_boot=N_BOOT)
                    r.update(experiment="E4", split=split, a=rule, b="CONF", model=model, coverage=cov, primary=False); comps.append(r)
    # no abstention reference
    for split in ["TEMPORAL", "NOVEL"]:
        for model in SEL_MODELS:
            r = paired_compare(tab(split, model, "CONF", 0.9), tab(split, model, "NONE", 1.0), species_of, label=f"E4 CONF cov 0.9 vs no abstention [{split}, {model}]", n_boot=N_BOOT)
            r.update(experiment="E4", split=split, a="CONF", b="NONE", model=model, coverage=0.9, primary=False); comps.append(r)

def zlib_crc(s):
    import zlib; return zlib.crc32(s.encode())

# ------------------------------------------------------------------ E5: conformal
def run_e5(out, species_of, R, comps, primary):
    cf = pd.read_csv(out / "raw_conformal.csv")
    R["E5_design"] = dict(n_rows=int(len(cf)), sim_fallbacks=cf[(cf.design == "SIM") & (cf.variant == "mondrian") & (cf.model == "Proposed")].groupby("split").fallback.sum().to_dict(),
                          n_pair_splits=cf[(cf.design == "RAND") & (cf.variant == "mondrian") & (cf.model == "Proposed")].groupby("split").size().to_dict(), alpha=0.10)
    feas = cf[(cf.design == "SIM") & (cf.fallback == 0)][["org", "drug", "split", "split_id"]].drop_duplicates()
    ok = cf.merge(feas, on=["org", "drug", "split", "split_id"])            # only pair-splits in which SIM is feasible, so that all designs are compared on the same pair-splits
    R["E5_design"]["n_pair_splits_matched"] = ok[(ok.design == "RAND") & (ok.variant == "mondrian") & (ok.model == "Proposed")].groupby("split").size().to_dict()
    metrics = ["cov_R", "cov_S", "cov_all", "size", "p_single", "p_both", "p_empty", "single_err", "cov_R_flag", "cov_R_car", "ba_base"]
    pp = ok.groupby(["split", "model", "design", "variant", "org", "drug"], as_index=False)[metrics].mean()
    pp.to_csv(out / "conformal_by_pair.csv", index=False)
    means = []
    for (split, model, design, variant), g in pp.groupby(["split", "model", "design", "variant"]):
        v = g.set_index(["org", "drug"])
        for metric in metrics:
            x = v[metric].dropna()
            if len(x) == 0: continue
            m, lo, hi, n = cluster_boot_mean(x.values, [i[0] for i in x.index], n_boot=N_BOOT)
            means.append(dict(split=split, model=model, design=design, variant=variant, metric=metric, mean=m, lo=lo, hi=hi, n=n,
                              share_ge_085=float((x >= 0.85).mean()) if metric.startswith("cov") else None))
    R["E5_means"] = means
    def tab(split, model, design, variant, metric):
        g = pp[(pp.split == split) & (pp.model == model) & (pp.design == design) & (pp.variant == variant)].set_index(["org", "drug"])[metric]; return g
    pairs_ = [("NOVEL", "SIM", "RAND"), ("TEMPORAL", "LAST", "RAND"), ("TEMPORAL", "SIM", "RAND"), ("TEMPORAL", "SIM", "LAST")]
    for split, a_, b_ in pairs_:
        for model in CONF_MODELS_STATS:
            for metric in ["cov_R", "cov_S", "size", "cov_R_flag" if split == "TEMPORAL" else "cov_R_car"]:
                prim = (model == "Proposed" and metric == "cov_R" and (split, a_, b_) in [("NOVEL", "SIM", "RAND"), ("TEMPORAL", "LAST", "RAND")])
                r = paired_compare(tab(split, model, a_, "mondrian", metric), tab(split, model, b_, "mondrian", metric), species_of,
                                   label=f"E5 {metric}: {a_} vs {b_} [{split}, {model}]" + (" PRIMARY" if prim else ""), n_boot=N_BOOT_PRIMARY if prim else N_BOOT)
                r.update(experiment="E5", split=split, a=a_, b=b_, model=model, metric=metric, primary=prim); comps.append(r)
                if prim: primary.setdefault("E5", []).append(len(comps) - 1)
    # ablation: class-conditional versus marginal conformal (RAND calibration)
    for split in ["NOVEL", "TEMPORAL"]:
        for model in CONF_MODELS_STATS:
            for metric in ["cov_R", "cov_S"]:
                r = paired_compare(tab(split, model, "RAND", "mondrian", metric), tab(split, model, "RAND", "marginal", metric), species_of,
                                   label=f"E5 {metric}: class-conditional vs marginal [{split}, {model}, RAND]", n_boot=N_BOOT)
                r.update(experiment="E5", split=split, a="mondrian", b="marginal", model=model, metric=metric, primary=False); comps.append(r)
    # model contrast under each design: Proposed vs LR-A coverage of resistant isolates
    for split, designs in [("NOVEL", ["RAND", "SIM"]), ("TEMPORAL", ["RAND", "LAST", "SIM"])]:
        for design in designs:
            r = paired_compare(tab(split, "Proposed", design, "mondrian", "cov_R"), tab(split, "LR-A", design, "mondrian", "cov_R"), species_of,
                               label=f"E5 cov_R: Proposed vs LR-A [{split}, {design}]", n_boot=N_BOOT)
            r.update(experiment="E5", split=split, a="Proposed", b="LR-A", model="Proposed-LR-A", metric="cov_R", design=design, primary=False); comps.append(r)
    # distance from nominal 0.90 (descriptive)
    R["E5_nominal"] = 0.90

CONF_MODELS_STATS = ["Proposed", "LR-A"]

# ------------------------------------------------------------------ E6: adaptation
def run_e6(out, species_of, R, comps, primary):
    ad = pd.read_csv(out / "raw_adapt.csv")
    R["E6_design"] = dict(n_rows=int(len(ad)), n_pairs=int(ad[["org", "drug"]].drop_duplicates().shape[0]), n_draws=int(ad[(ad.model == "Proposed") & (ad.k == 0)].shape[0]),
                          mean_carriers=float(ad[(ad.model == "Proposed") & (ad.k == 0)].n_carriers.mean()), min_carriers=int(ad[(ad.model == "Proposed") & (ad.k == 0)].n_carriers.min()))
    ref = ad[ad.model == "R1"].drop(columns=["k"]); refs = []
    for k in sorted(ad.k.unique()): refs.append(ref.assign(k=k))
    ad = pd.concat([ad[ad.model != "R1"]] + refs, ignore_index=True)
    ad["car_recall"] = ad.car_tp / (ad.car_tp + ad.car_fn).replace(0, np.nan)
    pt = {}
    for metric in ["ba", "car_recall", "vme", "me"]:
        t = ad.groupby(["org", "drug", "split_id", "model", "k"], as_index=False)[metric].mean().groupby(["org", "drug", "model", "k"], as_index=False)[metric].mean()
        pt[metric] = t
    means = []
    for metric, t in pt.items():
        for (model, k), g in t.groupby(["model", "k"]):
            x = g.set_index(["org", "drug"])[metric].dropna()
            if len(x) == 0: continue
            m, lo, hi, n = cluster_boot_mean(x.values, [i[0] for i in x.index], n_boot=N_BOOT)
            means.append(dict(metric=metric, model=model, k=int(k), mean=m, lo=lo, hi=hi, n=n))
    R["E6_means"] = means
    t = pt["ba"].pivot(index=["org", "drug"], columns=["model", "k"], values="ba")
    gain = {}
    for k in sorted(ad.k.unique()):
        k = int(k)
        for ref_ in ["LR-A", "GBT-A", "R1"]:
            r = paired_compare(t[("Proposed", k)], t[(ref_, k)], species_of, label=f"E6 BA: Proposed vs {ref_} at k={k}", n_boot=N_BOOT)
            r.update(experiment="E6", a="Proposed", b=ref_, k=k, primary=False); comps.append(r)
        gain[k] = t[("Proposed", k)] - t[("LR-A", k)]
    prim = paired_compare(gain[0], gain[10], species_of, label="E6 PRIMARY gain of Proposed over LR-A: k=0 minus k=10", n_boot=N_BOOT_PRIMARY)
    prim.update(experiment="E6", a="gain_k0", b="gain_k10", primary=True); comps.append(prim); primary.setdefault("E6", []).append(len(comps) - 1)
    mb = t.mean()
    cross = None
    for k in sorted(ad.k.unique()):
        if abs(mb[("Proposed", int(k))] - mb[("LR-A", int(k))]) <= 0.01: cross = int(k); break
    R["E6_smallest_k_within_0.01"] = cross
    R["E6_gain_by_k"] = {int(k): dict(mean_gain=float(g.mean()), n=int(g.notna().sum())) for k, g in gain.items()}

# ------------------------------------------------------------------ driver
def run_review3_stats(out_dir, log=print):
    out = pathlib.Path(out_dir); df = pd.read_csv(out / "raw_results.csv", usecols=["org", "drug"])
    species_of = {(o, d): o for o, d in df.drop_duplicates().itertuples(index=False)}
    R, comps, primary = {}, [], {}
    if (out / "novelty_levels.parquet").exists() and (out / "predictions.parquet").exists(): run_e4(out, species_of, R, comps, primary)
    if (out / "raw_conformal.csv").exists(): run_e5(out, species_of, R, comps, primary)
    if (out / "raw_adapt.csv").exists(): run_e6(out, species_of, R, comps, primary)
    # Holm within each primary family; BH over everything else
    for fam, ids in primary.items():
        adj = holm([comps[i]["wilcoxon_p"] for i in ids])
        for i, p in zip(ids, adj): comps[i]["wilcoxon_p_holm"] = float(p); comps[i]["family"] = fam
    rest = [i for i in range(len(comps)) if not comps[i].get("primary")]
    padj = bh([comps[i]["wilcoxon_p"] for i in rest]) if rest else []
    for i, p in zip(rest, padj): comps[i]["wilcoxon_p_bh"] = float(p)
    R["comparisons"] = comps
    json.dump(_clean(R), open(out / "review3_stats.json", "w"), indent=1, allow_nan=False)
    log(f"review3 stats written ({len(comps)} comparisons; primary families {{{', '.join(f'{k}: {len(v)}' for k, v in primary.items())}}})")
    return R
