"""Statistics for the exploratory experiments E1 (tuned baselines) and E2 (whole-family hold-out); see experiments/DEVIATIONS.md D5.
Same machinery as the main analysis (pair-level means, Hodges-Lehmann difference with two-stage species-clustered bootstrap, Wilcoxon signed-rank test);
all p-values are exploratory and Benjamini-Hochberg adjusted over the whole file."""
import json, pathlib
import numpy as np, pandas as pd
from .analyze import pair_table, paired_compare, bh, cluster_boot_mean

def _means(pt, split, models, extra=None):
    out = []
    for m in models:
        if m not in pt.columns: continue
        v = pt[m].dropna(); mm, lo, hi = cluster_boot_mean(v.values, [i[0] for i in v.index], n_boot=2000)[:3]
        out.append(dict(split=split, model=m, mean=float(mm), lo=float(lo), hi=float(hi), n=int(len(v)), **(extra or {})))
    return out

def run_review2_stats(out_dir, log=print):
    out = pathlib.Path(out_dir); df = pd.read_csv(out / "raw_results.csv"); R = {}
    species_of = {(o, d): o for o, d in df[["org", "drug"]].drop_duplicates().itertuples(index=False)}
    comps = []
    # ---------------- E1: tuned baselines
    if (out / "raw_tuned.csv").exists():
        tu = pd.read_csv(out / "raw_tuned.csv")
        full = pd.concat([df[df.model.isin(["LR-A", "GBT-A", "Proposed"]) & df.split.isin(["TEMPORAL", "NOVEL"])], tu], ignore_index=True)
        means, hp = [], []
        for split in ["TEMPORAL", "NOVEL"]:
            for metric in ["ba", "vme", "me"]:
                pt = pair_table(full, split, metric)
                means += [dict(metric=metric, **r) for r in _means(pt, split, ["LR-A", "LR-A-cv", "GBT-A", "GBT-A-cv", "Proposed", "Proposed-cv"])]
            pt = pair_table(full, split, "ba")
            for a_, b_ in [("Proposed-cv", "LR-A-cv"), ("Proposed-cv", "GBT-A-cv"), ("Proposed", "LR-A-cv"), ("Proposed", "GBT-A-cv"),
                           ("LR-A-cv", "LR-A"), ("GBT-A-cv", "GBT-A"), ("Proposed-cv", "Proposed")]:
                r = paired_compare(pt[a_], pt[b_], species_of, label=f"E1 {a_} vs {b_} [{split}]", n_boot=2000); r.update(split=split, a=a_, b=b_, experiment="E1"); comps.append(r)
            sub = tu[tu.split == split]
            for m in ["LR-A-cv", "Proposed-cv", "GBT-A-cv"]:
                vc = sub[sub.model == m].hp.value_counts(normalize=True)
                hp.append(dict(split=split, model=m, n_fits=int((sub.model == m).sum()), shares={k: float(v) for k, v in vc.items()}))
        R["E1_means"] = means; R["E1_hyperparameters"] = hp
    # ---------------- E2: whole-family hold-out
    if (out / "raw_novelfam.csv").exists():
        nf = pd.read_csv(out / "raw_novelfam.csv")
        R["E2_design"] = dict(n_rows=int(len(nf)), n_pairs=int(nf[["org", "drug"]].drop_duplicates().shape[0]), n_draws=int(nf[nf.model == "Proposed"].shape[0]),
                              pairs_per_species=nf[nf.model == "Proposed"].groupby("org").drug.nunique().to_dict(),
                              mean_cand_families=float(nf[nf.model == "Proposed"].groupby(["org", "drug"]).n_cand.mean().mean()),
                              mean_withheld_families=float(nf[nf.model == "Proposed"].n_heldout.mean()))
        means, rec = [], []
        for metric in ["ba", "vme", "me"]:
            pt = pair_table(nf, "NOVELFAM", metric)
            means += [dict(metric=metric, **r) for r in _means(pt, "NOVELFAM", FAM)]
        pt = pair_table(nf, "NOVELFAM", "ba")
        for a_, b_ in [("Proposed", "LR-A"), ("Proposed", "GBT-A"), ("Proposed", "R1"), ("LR-H", "Proposed"), ("GBT-MR", "GBT-A")]:
            r = paired_compare(pt[a_], pt[b_], species_of, label=f"E2 {a_} vs {b_} [NOVELFAM]", n_boot=2000); r.update(split="NOVELFAM", a=a_, b=b_, experiment="E2"); comps.append(r)
        for m in FAM:
            s = nf[nf.model == m]; tp, fn = s.car_tp.sum(), s.car_fn.sum()
            rec.append(dict(model=m, carrier_recall=float(tp / (tp + fn)) if tp + fn else None, n_resistant_carrier_draws=int(tp + fn)))
        R["E2_carrier_recall"] = rec; R["E2_means"] = means
        # same pairs, same models in the allele-level unseen-allele hold-out (NOVEL) for a like-for-like contrast of the gain
        pairs = pt.dropna().index
        pn = pair_table(df, "NOVEL", "ba", ["LR-A", "Proposed", "GBT-A", "LR-H"]).reindex(pairs)
        ok = pn.dropna().index
        gain_fam = (pt.loc[ok, "Proposed"] - pt.loc[ok, "LR-A"]); gain_all = (pn.loc[ok, "Proposed"] - pn.loc[ok, "LR-A"])
        r = paired_compare(gain_fam, gain_all, species_of, label="E2 gain(Proposed-LR-A) NOVELFAM vs NOVEL, same pairs", n_boot=2000); r.update(split="NOVELFAM-vs-NOVEL", a="gain_NOVELFAM", b="gain_NOVEL", experiment="E2")
        comps.append(r)
        R["E2_same_pairs"] = dict(n=int(len(ok)), mean_gain_novelfam=float(gain_fam.mean()), mean_gain_novel=float(gain_all.mean()),
                                 mean_ba_LR_A_novelfam=float(pt.loc[ok, "LR-A"].mean()), mean_ba_LR_A_novel=float(pn.loc[ok, "LR-A"].mean()),
                                 mean_ba_Proposed_novelfam=float(pt.loc[ok, "Proposed"].mean()), mean_ba_Proposed_novel=float(pn.loc[ok, "Proposed"].mean()))
        # per species gain
        g = (pt["Proposed"] - pt["LR-A"]).dropna()
        R["E2_species_gain"] = [dict(org=o, n_pairs=int(len(v)), mean_gain=float(v.mean())) for o, v in g.groupby(level=0)]
    # ---------------- E3: dose-response of the gain on the share of unseen elements whose family / class was seen in training (pair level; descriptive)
    covp = out / "coverage_unseen_by_split.csv"
    if covp.exists():
        from scipy import stats as sps
        cov = pd.read_csv(covp); e3 = []
        for split in ["NOVEL", "TEMPORAL"]:
            pt = pair_table(df, split, "ba", ["Proposed", "LR-A"]).dropna(); gain = pt["Proposed"] - pt["LR-A"]
            c = cov[cov.split == split].groupby(["org", "drug"])[["n_occ", "occ_family_seen", "occ_class_seen", "occ_anyH_seen"]].sum()
            for name, col in [("family", "occ_family_seen"), ("class", "occ_class_seen"), ("any_ancestor", "occ_anyH_seen")]:
                share = (c[col] / c["n_occ"]).reindex(gain.index).dropna(); g = gain.reindex(share.index)
                rho, p = sps.spearmanr(share.values, g.values)
                e3.append(dict(split=split, coverage=name, n_pairs=int(len(share)), spearman_rho=float(rho), p_unadjusted=float(p),
                               mean_share=float(share.mean()), mean_gain=float(g.mean())))
        R["E3_dose_response"] = e3
    padj = bh([r["wilcoxon_p"] for r in comps]) if comps else []
    for r, p in zip(comps, padj): r["wilcoxon_p_bh"] = float(p)
    R["comparisons"] = comps
    json.dump(R, open(out / "review2_stats.json", "w"), indent=1, default=float)
    log(f"review2 stats written ({len(comps)} comparisons)"); return R

FAM = ["R1", "LR-A", "GBT-A", "LR-H", "GBT-MR", "Proposed"]
