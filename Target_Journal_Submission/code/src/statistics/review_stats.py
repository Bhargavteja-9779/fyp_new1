"""Statistics for the review-driven checks (exploratory; DEVIATIONS.md D3.7): negative control, isolate-weighted sensitivity."""
import json, pathlib
import numpy as np, pandas as pd
from .analyze import pair_table, paired_compare, bh, cluster_boot_mean, RNG_SEED

def _weighted_boot(d, w, species, n_boot=5000):
    d, w, species = np.asarray(d, float), np.asarray(w, float), np.asarray(species)
    est = float(np.sum(w * d) / np.sum(w)); rng = np.random.default_rng(RNG_SEED + 7)
    uniq = np.unique(species); idx_by = {s: np.where(species == s)[0] for s in uniq}; out = np.empty(n_boot)
    for b in range(n_boot):
        ss = rng.choice(uniq, len(uniq), replace=True)
        pick = np.concatenate([rng.choice(idx_by[s], len(idx_by[s]), replace=True) for s in ss])
        out[b] = np.sum(w[pick] * d[pick]) / np.sum(w[pick])
    return est, float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))

def run_review_stats(out_dir, log=print):
    out = pathlib.Path(out_dir); df = pd.read_csv(out / "raw_results.csv"); R = {}
    species_of = {(o, d): o for o, d in df[["org", "drug"]].drop_duplicates().itertuples(index=False)}
    # ---- negative control
    if (out / "raw_negctl.csv").exists():
        full = pd.concat([df[df.model.isin(["Proposed", "LR-A", "LR-H"])], pd.read_csv(out / "raw_negctl.csv")], ignore_index=True)
        comps = [("Proposed", "Proposed-shuf"), ("Proposed-shuf", "LR-A"), ("LR-H", "LR-H-shuf"), ("LR-H-shuf", "LR-A"), ("Proposed", "LR-A")]
        rows, means = [], []
        for split in ["NOVEL", "TEMPORAL", "GROUP"]:
            pt = pair_table(full, split, "ba")
            for m in ["LR-A", "LR-H", "LR-H-shuf", "Proposed", "Proposed-shuf"]:
                if m in pt.columns:
                    v = pt[m].dropna(); mm, lo, hi, n_ = cluster_boot_mean(v.values, [i[0] for i in v.index])
                    means.append(dict(split=split, model=m, mean=float(mm), lo=float(lo), hi=float(hi), n=int(n_)))
            for a_, b_ in comps:
                r = paired_compare(pt[a_], pt[b_], species_of, label=f"{a_} vs {b_} [{split}]", n_boot=2000); r.update(split=split, a=a_, b=b_); rows.append(r)
        padj = bh([r["wilcoxon_p"] for r in rows])
        for r, p in zip(rows, padj): r["wilcoxon_p_bh"] = float(p)
        R["negative_control"] = rows; R["negative_control_means"] = means
    # ---- isolate-weighted sensitivity of H1/H2
    wrows = []
    for split in ["NOVEL", "TEMPORAL", "GROUP", "RAND"]:
        pt = pair_table(df, split, "ba", ["Proposed", "LR-A"]).dropna()
        n = df[(df.split == split) & (df.model == "LR-A")].groupby(["org", "drug"]).n_test.mean().reindex(pt.index)
        d = (pt["Proposed"] - pt["LR-A"]).values; sp = [i[0] for i in pt.index]
        est, lo, hi = _weighted_boot(d, n.values, sp)
        wrows.append(dict(split=split, n_pairs=int(len(d)), weighted_mean_diff=est, lo=lo, hi=hi, unweighted_mean_diff=float(d.mean())))
    R["isolate_weighted"] = wrows
    # ---- species jackknife: leave one species group out of the H1/H2 comparison against LR-A (only eight species clusters)
    jr = []
    for split in ["NOVEL", "TEMPORAL"]:
        pt = pair_table(df, split, "ba", ["Proposed", "LR-A"]).dropna()
        spc = np.array([i[0] for i in pt.index])
        for sp_out in [None] + sorted(set(spc)):
            keep = spc != sp_out if sp_out else np.ones(len(spc), bool)
            sub = pt[keep]; r = paired_compare(sub["Proposed"], sub["LR-A"], species_of, label=f"jackknife {split} -{sp_out}", n_boot=2000)
            jr.append(dict(split=split, left_out=sp_out or "none", n_pairs=int(keep.sum()), n_species=int(len(set(spc[keep]))), mean_diff=float((sub["Proposed"] - sub["LR-A"]).mean()),
                           hl=float(r["hl"]), hl_lo=float(r["hl_lo"]), hl_hi=float(r["hl_hi"]), wilcoxon_p=float(r["wilcoxon_p"])))
    R["species_jackknife"] = jr
    cj = out / "coverage_unseen.json"
    if cj.exists(): R["coverage_unseen"] = json.load(open(cj))
    json.dump(R, open(out / "review_checks.json", "w"), indent=1, default=float)
    log("review stats written")
    return R
