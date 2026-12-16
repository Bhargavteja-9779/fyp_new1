"""Publication figures generated from results files only (PNG 300 dpi + PDF).  Static figures: direct labels and
marker shape carry identity in addition to colour; the associated numbers are available as tables/*.csv."""
import json, pathlib
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

INK, INK2, GRID, BG = "#191919", "#666666", "#e6e6e6", "#ffffff"
# entity -> (colour, marker); fixed across all figures. Validated slots 1-3 of the reference palette + neutral greys for context models.
STYLE = {
    "Proposed": ("#257de0", "o"), "LR-A": ("#f47230", "s"), "GBT-A": ("#00b894", "^"),
    "R1": ("#666666", "D"), "R1b": ("#4d4d4d", "d"), "R2": ("#9a9a9a", "v"), "RF-A": ("#b5b5b5", "P"), "MLP-A": ("#8c8c8c", "X"),
    "LR-H": ("#6aa7ea", "h"), "GBT-MR": ("#5fd0b8", "<"),
}
LABEL = {"R1": "R1 catalogue rule", "R1b": "R1b catalogue rule (post hoc)", "R2": "R2 calibrated rule", "LR-A": "LR-A (alleles)", "RF-A": "RF-A", "GBT-A": "GBT-A (alleles)",
         "MLP-A": "MLP-A", "LR-H": "LR-H (no alleles)", "GBT-MR": "GBT-MR (A+H+K)", "Proposed": "Proposed"}
ORDER = ["R1", "R1b", "R2", "LR-A", "RF-A", "GBT-A", "MLP-A", "LR-H", "GBT-MR", "Proposed"]
SPECIES_NAME = {"Escherichia_coli_Shigella": "E. coli/Shigella", "Salmonella": "Salmonella", "Klebsiella": "Klebsiella", "Campylobacter": "Campylobacter",
                "Staphylococcus_aureus": "S. aureus", "Pseudomonas_aeruginosa": "P. aeruginosa", "Acinetobacter": "Acinetobacter", "Neisseria_gonorrhoeae": "N. gonorrhoeae"}
SPLITS = ["RAND", "GROUP", "TEMPORAL", "NOVEL"]
SPLIT_NAME = {"RAND": "Random 5-fold", "GROUP": "SNP-cluster-disjoint", "TEMPORAL": "Temporal hold-out", "NOVEL": "Unseen-allele hold-out",
              "BIOPROJECT": "Leave-one-bioproject-out", "LOSO": "Leave-one-species-out"}

def _style():
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "font.family": "DejaVu Sans", "font.size": 8,
                         "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "grid.color": GRID, "grid.linewidth": 0.6,
                         "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100})

def _save(fig, fdir, name):
    fig.savefig(fdir / f"{name}.png", dpi=300, bbox_inches="tight"); fig.savefig(fdir / f"{name}.pdf", bbox_inches="tight"); plt.close(fig)

def _panel_letter(ax, s):
    ax.text(-0.02, 1.06, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="right")

# ------------------------------------------------------------------------------------------------ Fig 1
def fig_schematic(fdir):
    fig, ax = plt.subplots(figsize=(7.2, 3.6)); ax.set_xlim(-1, 101); ax.set_ylim(0, 52); ax.axis("off")
    def box(x, y, w, h, txt, fc="#f4f6fa", ec=INK2, fs=7.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=fc, ec=ec, lw=0.9))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, color=INK)
    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, color=INK2, lw=0.9))
    ax.text(0, 51.5, "a  Multi-resolution encoding of one detected element", fontsize=9, fontweight="bold", va="top")
    box(1, 30, 22, 9, "AMRFinderPlus hit\nblaCTX-M-15", fc="#ffffff")
    arrow(24, 34.5, 31, 42); arrow(24, 34.5, 31, 34.5); arrow(24, 34.5, 31, 27)
    box(31, 39, 31, 6, "A  allele: A:blaCTX-M-15", fc="#fde9df", ec="#f47230")
    box(31, 31.5, 31, 6, "H  ancestors: blaCTX-M, bla, ...", fc="#e3effc", ec="#257de0")
    box(31, 24, 31, 6, "K  class: CEPHALOSPORIN", fc="#e3f7f2", ec="#00b894")
    box(70, 27, 29, 14, "Isolate vector\nx = [ A | H | K ]\n(sparse 0/1)", fc="#ffffff")
    arrow(63, 42, 69.5, 37); arrow(63, 34.5, 69.5, 34.5); arrow(63, 27, 69.5, 31)
    ax.text(0, 19.5, "b  Allele masking during training (replication K = 5, mask probability p = 0.3)", fontsize=9, fontweight="bold", va="top")
    box(1, 5, 20, 8, "training isolate\nA  H  K", fc="#ffffff")
    box(28, 9.5, 28, 5.2, "copy 0:  A H K  (clean)", fc="#ffffff")
    box(28, 2.3, 28, 5.2, "copies 1-4:  A dropped w.p. p", fc="#fde9df", ec="#f47230")
    arrow(22, 10.5, 27.5, 12); arrow(22, 7.5, 27.5, 5)
    box(63, 3.5, 36, 10, "L2-logistic regression, weights 1/K.\nAn unseen allele at test time leaves\nits H and K entries active.", fc="#e3effc", ec="#257de0", fs=7)
    arrow(57, 12, 62.5, 10); arrow(57, 5, 62.5, 7)
    _save(fig, fdir, "fig1_method_schematic")

# ------------------------------------------------------------------------------------------------ Fig 2
def fig_main(summ, fdir):
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 3.1), sharey=True)
    models = [m for m in ORDER if m in set(summ.model)]
    for ax, s in zip(axes, SPLITS):
        d = summ[(summ.split == s) & (summ.metric == "ba")].set_index("model")
        for yi, m in enumerate(models):
            if m not in d.index: continue
            r = d.loc[m]; c, mk = STYLE[m]
            ax.errorbar(r["mean"], yi, xerr=[[r["mean"] - r.lo], [r.hi - r["mean"]]], fmt=mk, color=c, ms=5 if m != "Proposed" else 6.5, mec="white", mew=0.8,
                        elinewidth=1.4, capsize=0, zorder=3 if m == "Proposed" else 2)
        ax.set_title("abcd"[SPLITS.index(s)] + "  " + {"RAND": "Random\n5-fold", "GROUP": "Cluster-\ndisjoint", "TEMPORAL": "Temporal\nhold-out", "NOVEL": "Unseen-allele\nhold-out"}[s],
                     fontsize=8, color=INK, loc="left", fontweight="bold"); ax.grid(axis="x"); ax.set_xlabel("Balanced accuracy")
        lo = np.nanmin(d.lo) if len(d) else 0.7; ax.set_xlim(max(0.5, np.floor(lo * 50) / 50 - 0.02), 1.0)
    axes[0].set_yticks(range(len(models))); axes[0].set_yticklabels([LABEL[m] for m in models]); axes[0].invert_yaxis()
    fig.suptitle("Mean over species-drug pairs, 95% species-clustered bootstrap CI", fontsize=7.5, color=INK2, y=0.02, va="top")
    fig.tight_layout(); _save(fig, fdir, "fig2_balanced_accuracy_by_regime")

# ------------------------------------------------------------------------------------------------ Fig 3
def fig_paired(df, S, fdir):
    from ..statistics.analyze import pair_table
    comps = [("LR-A", "LR-A"), ("R1", "R1")]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.0), sharey="row")
    for ri, (comp, cname) in enumerate(comps):
        for ci, s in enumerate(["NOVEL", "TEMPORAL"]):
            ax = axes[ri, ci]; pt = pair_table(df, s, "ba")
            if comp not in pt.columns: ax.axis("off"); continue
            d = (pt["Proposed"] - pt[comp]).dropna(); orgs = sorted({i[0] for i in d.index}); rng = np.random.default_rng(3)
            for xi, o in enumerate(orgs):
                v = d[[i[0] == o for i in d.index]].values
                ax.scatter(xi + rng.uniform(-0.18, 0.18, len(v)), v, s=14, color=STYLE["Proposed"][0], edgecolor="white", linewidth=0.5, alpha=0.9, zorder=3)
                ax.hlines(np.median(v), xi - 0.28, xi + 0.28, color=INK, lw=1.2, zorder=4)
            ax.axhline(0, color=INK2, lw=0.8); ax.grid(axis="y")
            ax.set_xticks(range(len(orgs))); ax.set_xticklabels([SPECIES_NAME.get(o, o) for o in orgs], rotation=40, ha="right", fontsize=7)
            rec = [r for r in S["confirmatory"] if r["split"] == s and r["comparator"] == comp]
            sub = ""
            if rec:
                r = rec[0]; sub = f"\nn = {r['n']} pairs; HL {r['hl']:+.3f} ({r['hl_lo']:+.3f} to {r['hl_hi']:+.3f})" if r.get("hl") is not None else f"\nn = {r['n']} pairs"
            ax.set_title(f"{'Unseen-allele' if s == 'NOVEL' else 'Temporal'}: Proposed − {comp}" + sub, fontsize=7, loc="right")
            if ci == 0: ax.set_ylabel("Δ balanced accuracy (per pair)")
            _panel_letter(ax, "abcd"[ri * 2 + ci])
    fig.tight_layout(); _save(fig, fdir, "fig3_paired_differences")

# ------------------------------------------------------------------------------------------------ Fig 4
def fig_ablation(S, fdir):
    """Paired differences (variant minus Proposed) in per-pair balanced accuracy; Hodges-Lehmann estimate with species-clustered 95% CI."""
    variants = ["LR-A", "LR-Honly", "LR-H", "LR-AH", "LR-AK", "LR-MR", "Proposed-noH", "Proposed-noK", "Proposed-p0.1", "Proposed-p0.5", "Proposed-p0.7", "GBT-MR"]
    nm = {"LR-A": "Alleles only (A)", "LR-Honly": "Hierarchy only (H)", "LR-H": "H + K (no alleles)", "LR-AH": "A + H", "LR-AK": "A + K", "LR-MR": "A + H + K, no masking",
          "Proposed-noH": "Proposed without H", "Proposed-noK": "Proposed without K", "Proposed-p0.1": "Proposed, p = 0.1", "Proposed-p0.5": "Proposed, p = 0.5",
          "Proposed-p0.7": "Proposed, p = 0.7", "GBT-MR": "GBT on A + H + K"}
    ab = pd.DataFrame(S["ablation"]); ab = ab[ab.ref == "Proposed"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.4), sharey=True)
    for ax, s_ in zip(axes, ["GROUP", "TEMPORAL", "NOVEL"]):
        d = ab[ab.split == s_].set_index("model")
        for yi, v in enumerate(variants):
            if v not in d.index: continue
            r = d.loc[v]; col = "#f47230" if v == "LR-A" else "#555555"
            ax.errorbar(r.hl, yi, xerr=[[r.hl - r.hl_lo], [r.hl_hi - r.hl]], fmt="o", color=col, ms=4.5, mec="white", elinewidth=1.2)
        ax.axvline(0, color=STYLE["Proposed"][0], lw=1.0); ax.grid(axis="x")
        ax.set_title("abc"["GROUP TEMPORAL NOVEL".split().index(s_)] + "  " + SPLIT_NAME[s_].replace(" ", "\n", 1), fontsize=8, loc="left", fontweight="bold")
        ax.set_xlabel("Δ BA vs Proposed (HL, 95% CI)", fontsize=7.5)
        if s_ == "NOVEL": ax.set_xlim(-0.1, 0.03)
        if s_ == "GROUP": ax.set_xlim(-0.022, 0.006)
    axes[0].set_yticks(range(len(variants))); axes[0].set_yticklabels([nm[v] for v in variants]); axes[0].invert_yaxis()
    fig.tight_layout(); _save(fig, fdir, "fig4_ablation")

# ------------------------------------------------------------------------------------------------ Fig 5
def fig_robust(out, fdir):
    rb = pd.read_csv(out / "raw_robustness.csv"); df = pd.read_csv(out / "raw_results.csv")
    exps = [("label_noise", "Training labels flipped"), ("element_dropout", "Elements missed at test"),
            ("train_size", "Training-set fraction"), ("minority_down", "Minority fraction kept")]
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.0), sharey="row")
    for ri, s in enumerate(["GROUP", "TEMPORAL"]):
        base = df[(df.split == s) & (df.model.isin(["Proposed", "LR-A", "GBT-A", "R1"]))].groupby(["org", "drug", "model"]).ba.mean()
        for ci, (e, lab) in enumerate(exps):
            ax = axes[ri, ci]; d = rb[(rb.experiment == e) & (rb.split == s)]
            for m in ["R1", "LR-A", "GBT-A", "Proposed"]:
                g = d[d.model == m]
                if g.empty: continue
                pp = g.groupby(["org", "drug", "level"]).ba.mean().reset_index()
                b0 = base[base.index.get_level_values("model") == m].groupby(["org", "drug"]).mean()
                lv = sorted(pp.level.unique()); ys = [pp[pp.level == l].ba.mean() for l in lv]
                if e in ("label_noise", "element_dropout"): lv = [0.0] + lv; ys = [b0.reindex(pp[["org", "drug"]].drop_duplicates().set_index(["org", "drug"]).index).mean()] + ys
                else: lv = lv + [1.0]; ys = ys + [b0.reindex(pp[["org", "drug"]].drop_duplicates().set_index(["org", "drug"]).index).mean()]
                c, mk = STYLE[m]; ax.plot(lv, ys, "-", marker=mk, color=c, ms=4.5, lw=1.4 if m == "Proposed" else 1.1, mec="white", mew=0.6, label=LABEL[m])
            ax.grid(axis="y")
            if ri == 1: ax.set_xlabel(lab, fontsize=7)
            if ci == 0: ax.set_ylabel(f"BA — {SPLIT_NAME[s]}")
            if ri == 0: _panel_letter(ax, "abcd"[ci])
    h, l = axes[0, 1].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=7.5, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.04, 1, 1)); _save(fig, fdir, "fig5_robustness")

# ------------------------------------------------------------------------------------------------ Fig 6
def fig_triage(S, out, fdir):
    ea = json.load(open(out / "error_analysis.json")); tax = pd.read_csv(out / "error_taxonomy.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]; e = pd.DataFrame(ea["error_rate_by_flag"]); models = ["R1b", "LR-A", "GBT-A", "Proposed"]; w = 0.36
    from matplotlib.patches import Patch
    off = {"TEMPORAL": 0, "NOVEL": len(models) + 0.8}
    for s_, o in off.items():
        for i, m in enumerate(models):
            r = e[(e.split == s_) & (e.model == m)].iloc[0]; c = STYLE[m][0]
            ax.bar(o + i - w / 2, 100 * r.unflagged_error, w, color=c, alpha=0.45); ax.bar(o + i + w / 2, 100 * r.flagged_error, w, color=c)
    ax.set_xticks([o + i for o in off.values() for i in range(len(models))]); ax.set_xticklabels([LABEL[m].split(" ")[0] for _ in off for m in models], fontsize=6.5, rotation=30, ha="right")
    for s_, o in off.items(): ax.text(o + (len(models) - 1) / 2, ax.get_ylim()[1] * 0.97, SPLIT_NAME[s_], ha="center", fontsize=7.5, color=INK)
    ax.set_ylabel("Error rate (%)"); ax.grid(axis="y")
    ax.legend(handles=[Patch(fc="#bbbbbb", label="no unseen element (light)"), Patch(fc="#555555", label="≥1 unseen element (dark)")], fontsize=6.5, loc="center left", bbox_to_anchor=(0.0, 0.62))
    _panel_letter(ax, "a")
    ax = axes[1]
    order = ["VME: carries an unseen element", "VME: mechanism present but called S", "VME: no catalogue mechanism for the drug",
             "ME: carries an unseen element", "ME: mechanism present, isolate S", "ME: no catalogue mechanism for the drug"]
    cols = ["#f47230", "#f9a77d", "#fcd3be", "#257de0", "#7fb3ee", "#c4dcf7"]; hat = ["//", "", "", "//", "", ""]
    for yi, s_ in enumerate(["TEMPORAL", "NOVEL"]):
        t = tax[(tax.split == s_) & (tax.model == "Proposed")].set_index("error_class"); left = 0
        for k, c, h in zip(order, cols, hat):
            v = 100 * t.share_of_errors.get(k, 0); ax.barh(yi, v, left=left, color=c, edgecolor="white", linewidth=0.8, hatch=h, height=0.55)
            if v > 7: ax.text(left + v / 2, yi, f"{v:.0f}", ha="center", va="center", fontsize=6.5, color=INK)
            left += v
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Temporal", "Unseen-allele"]); ax.invert_yaxis(); ax.set_xlabel("Share of Proposed model's errors (%)"); ax.set_xlim(0, 100)
    ax.legend(handles=[Patch(fc=c, hatch=h, ec="white", label=k) for k, c, h in zip(order, cols, hat)], fontsize=5.8, loc="upper center", bbox_to_anchor=(0.45, -0.28), ncol=2)
    _panel_letter(ax, "b"); fig.tight_layout(); _save(fig, fdir, "fig6_novelty_flag_and_error_taxonomy")

def fig_gain_heatmap(out, fdir):
    g = pd.read_csv(out / "gain_by_pair.csv"); fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True)
    for ax, s_ in zip(axes, ["NOVEL", "TEMPORAL"]):
        d = g[g.split == s_].groupby(["org", "drug_class"]).gain.mean().unstack(); d = d.loc[[o for o in SPECIES_NAME if o in d.index]]
        im = ax.imshow(d.values, cmap="RdBu", vmin=-0.2, vmax=0.2, aspect="auto"); ax.set_xticks(range(d.shape[1])); ax.set_xticklabels([c.replace("_betalactam", "").replace("_pathway", "") for c in d.columns], rotation=60, ha="right", fontsize=6.5)
        ax.set_yticks(range(d.shape[0])); ax.set_yticklabels([SPECIES_NAME[o] for o in d.index], fontsize=7)
        for i in range(d.shape[0]):
            for j in range(d.shape[1]):
                v = d.values[i, j]
                if np.isfinite(v): ax.text(j, i, f"{100 * v:.0f}", ha="center", va="center", fontsize=5.5, color=INK)
        ax.set_title(("a  " if s_ == "NOVEL" else "b  ") + SPLIT_NAME[s_], fontsize=8, loc="left", fontweight="bold")
    cb = fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02); cb.set_label("Δ BA, Proposed − LR-A (×100)", fontsize=7); cb.ax.tick_params(labelsize=6.5)
    _save(fig, fdir, "fig8_gain_by_species_and_drug_class")

# ------------------------------------------------------------------------------------------------ Fig 7
def fig_shift(out, fdir):
    rb = pd.read_csv(out / "raw_robustness.csv"); fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    for ax, s, t in zip(axes, ["bioproject", "loso"], ["Leave-one-bioproject-out", "Leave-one-species-out"]):
        d = rb[rb.experiment == s]
        ms = [m for m in ["R1", "LR-A", "GBT-A", "Proposed"] if m in set(d.model)]
        for i, m in enumerate(ms):
            v = d[d.model == m].groupby(["org", "drug"]).ba.mean().dropna(); c, mk = STYLE[m]
            ax.scatter(np.full(len(v), i) + np.random.default_rng(2).uniform(-0.16, 0.16, len(v)), v, s=12, color=c, alpha=0.55, edgecolor="none")
            ax.hlines(v.mean(), i - 0.3, i + 0.3, color=INK, lw=1.4)
        ax.set_xticks(range(len(ms))); ax.set_xticklabels([LABEL[m] for m in ms], fontsize=7, rotation=15); ax.set_title(t, fontsize=8); ax.grid(axis="y")
    axes[0].set_ylabel("Balanced accuracy (per pair)")
    for i, a in enumerate(axes): _panel_letter(a, "ab"[i])
    fig.tight_layout(); _save(fig, fdir, "fig7_bioproject_and_cross_species")

# ------------------------------------------------------------------------------------------------ Fig 9 (manuscript Fig. 7): deployment safeguards
RULE_LABEL = {"NONE": "No\nabstention", "RAND": "Random\n10%", "LEVEL": "Novelty\nlevel", "CONF": "Confidence", "COMB_l0.5": "Confidence\n+ level"}

def fig_safeguards(out, fdir):
    R = json.load(open(out / "review3_stats.json")); fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.6)); rng = np.random.default_rng(3)
    M = pd.DataFrame(R["E4_selective_means"]); rules = ["NONE", "RAND", "LEVEL", "CONF", "COMB_l0.5"]
    for ax, split, t in ((axes[0, 0], "NOVEL", "Unseen-allele hold-out"), (axes[0, 1], "TEMPORAL", "Temporal hold-out")):
        for j, m in enumerate(["LR-A", "GBT-A", "Proposed"]):
            c, mk = STYLE[m]; xs, ys, lo, hi = [], [], [], []
            for i, r in enumerate(rules):
                g = M[(M.split == split) & (M.model == m) & (M.rule == r) & (M.metric == "ber") & (M.coverage == (1.0 if r == "NONE" else 0.9))]
                if len(g) == 0: continue
                xs.append(i + (j - 1) * 0.12); ys.append(g["mean"].iloc[0]); lo.append(g["lo"].iloc[0]); hi.append(g["hi"].iloc[0])
            ax.plot(xs, ys, ls="none", marker=mk, color=c, ms=5, label=LABEL[m])
        ax.set_xticks(range(len(rules))); ax.set_xticklabels([RULE_LABEL[r] for r in rules], fontsize=6.5); ax.set_title(t, fontsize=8); ax.grid(axis="y")
        ax.set_ylabel("Balanced error of retained calls" if ax is axes[0, 0] else "")
    axes[0, 0].legend(fontsize=6.5, loc="upper right")
    C = pd.DataFrame(R["E5_means"]); C = C[(C.variant == "mondrian") & (C.metric == "cov_R")]
    ax = axes[1, 0]; groups = [("NOVEL", "RAND"), ("NOVEL", "SIM"), ("TEMPORAL", "RAND"), ("TEMPORAL", "LAST"), ("TEMPORAL", "SIM")]; xpos = [0, 1, 2.6, 3.6, 4.6]
    for j, m in enumerate(["LR-A", "Proposed"]):
        c, mk = STYLE[m]; ys, lo, hi, xs = [], [], [], []
        for (sp_, de), x in zip(groups, xpos):
            g = C[(C.split == sp_) & (C.model == m) & (C.design == de)]
            ys.append(g["mean"].iloc[0]); lo.append(g["lo"].iloc[0]); hi.append(g["hi"].iloc[0]); xs.append(x + (j - 0.5) * 0.18)
        ax.plot(xs, ys, ls="none", marker=mk, color=c, ms=5, label=LABEL[m])
    ax.axhline(0.90, color=INK2, lw=0.8, ls="--"); ax.text(5.0, 0.9015, "nominal 0.90", fontsize=6.5, color=INK2, ha="right", va="bottom")
    ax.set_xticks(xpos); ax.set_xticklabels(["Random", "Simulated\nshift", "Random", "Most\nrecent", "Simulated\nshift"], fontsize=6.5)
    ax.text(0.5, 0.9195, "Unseen-allele", fontsize=7, ha="center", color=INK2); ax.text(3.6, 0.9195, "Temporal", fontsize=7, ha="center", color=INK2)
    ax.set_ylim(0.795, 0.925); ax.set_ylabel("Coverage of resistant isolates\n(class-conditional conformal)"); ax.grid(axis="y"); ax.legend(fontsize=6.5, loc="lower center", ncol=2)
    A = pd.DataFrame(R["E6_means"]); A = A[A.metric == "ba"]; ax = axes[1, 1]
    for m in ["R1", "LR-A", "GBT-A", "Proposed"]:
        g = A[A.model == m].sort_values("k"); c, mk = STYLE[m]
        ax.plot(range(len(g)), g["mean"], marker=mk, color=c, ms=5, lw=1.1, label=LABEL[m])
    ks = sorted(A.k.unique()); ax.set_xticks(range(len(ks))); ax.set_xticklabels([str(int(k)) for k in ks]); ax.set_xlabel("Labelled carriers added to training (k)")
    ax.set_ylim(0.775, 0.94); ax.set_ylabel("Balanced accuracy"); ax.grid(axis="y"); ax.legend(fontsize=6.5, loc="lower right", ncol=2)
    for i, a in enumerate(axes.ravel()): _panel_letter(a, "abcd"[i])
    fig.tight_layout(); _save(fig, fdir, "fig9_deployment_safeguards")

def make_figures(out_dir, fdir, log=print):
    out = pathlib.Path(out_dir); fdir = pathlib.Path(fdir); fdir.mkdir(parents=True, exist_ok=True); _style()
    df = pd.read_csv(out / "raw_results.csv"); summ = pd.read_csv(out / "summary_by_split_model.csv"); S = json.load(open(out / "statistics.json"))
    fig_schematic(fdir); fig_main(summ, fdir); fig_paired(df, S, fdir); fig_ablation(S, fdir)
    if (out / "error_analysis.json").exists(): fig_triage(S, out, fdir); fig_gain_heatmap(out, fdir)
    if (out / "raw_robustness.csv").exists(): fig_robust(out, fdir); fig_shift(out, fdir)
    if (out / "review3_stats.json").exists(): fig_safeguards(out, fdir)
    log("figures written to", fdir)
