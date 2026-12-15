"""Error analysis (Phase 19): where do the models fail, and does the unseen-element flag help triage?
Reads predictions.parquet (R1, R1b, LR-A, GBT-A, Proposed on TEMPORAL and NOVEL) and raw_results.csv."""
import json, pathlib
import numpy as np, pandas as pd, yaml

def _wide(pred, split):
    P = pred[(pred.split == split) & (pred.seed == 0)]
    keys = ["org", "drug", "split_id", "target_acc"]
    base = P[P.model == "Proposed"][keys + ["y", "pred", "prob", "flag"]].rename(columns={"pred": "pred_Proposed", "prob": "prob_Proposed"})
    for m in ["LR-A", "GBT-A", "R1", "R1b"]:
        sub = P[P.model == m][keys + ["pred"]].rename(columns={"pred": f"pred_{m}"})
        base = base.merge(sub, on=keys, how="left")
    return base

def taxonomy(w, model="Proposed"):
    """Mutually exclusive error classes for `model` (priority order given in the manuscript Methods)."""
    y, p = w["y"].values, w[f"pred_{model}"].values
    flag = w["flag"].values.astype(bool); mech = w["pred_R1"].fillna(0).values.astype(bool)
    cls = np.full(len(w), "correct", dtype=object)
    vme = (y == 1) & (p == 0); me = (y == 0) & (p == 1)
    cls[vme & flag] = "VME: carries an unseen element"
    cls[vme & ~flag & mech] = "VME: mechanism present but called S"
    cls[vme & ~flag & ~mech] = "VME: no catalogue mechanism for the drug"
    cls[me & flag] = "ME: carries an unseen element"
    cls[me & ~flag & mech] = "ME: mechanism present, isolate S"
    cls[me & ~flag & ~mech] = "ME: no catalogue mechanism for the drug"
    return cls

def triage(w, model="Proposed"):
    err = (w["y"].values != w[f"pred_{model}"].values); flag = w["flag"].values.astype(bool)
    n, e, nf, ef = len(w), int(err.sum()), int(flag.sum()), int((err & flag).sum())
    return dict(n=n, errors=e, flagged=nf, errors_flagged=ef, workload=nf / n, capture=ef / e if e else np.nan,
                precision=ef / nf if nf else np.nan, lift=(ef / nf) / (e / n) if nf and e else np.nan)

def run_error_analysis(out_dir, log=print):
    out = pathlib.Path(out_dir); pred = pd.read_parquet(out / "predictions.parquet"); res = {}
    classes = yaml.safe_load(open(pathlib.Path(__file__).resolve().parents[2] / "config" / "drug_classes.yaml"))
    d2c = {d: c for c, ds in classes.items() for d in ds}
    tax_rows, tri_rows = [], []
    for split in ["TEMPORAL", "NOVEL"]:
        w = _wide(pred, split)
        for model in ["Proposed", "LR-A", "GBT-A"]:
            cls = taxonomy(w, model); s = pd.Series(cls).value_counts()
            nerr = int((cls != "correct").sum())
            for k, v in s.items():
                if k != "correct": tax_rows.append(dict(split=split, model=model, error_class=k, count=int(v), share_of_errors=v / nerr, share_of_predictions=v / len(w)))
        for model in ["Proposed", "LR-A", "GBT-A"]:
            t = triage(w, model); t.update(split=split, model=model, level="pooled"); tri_rows.append(t)
        # per-pair triage for Proposed
        for (o, d), g in w.groupby(["org", "drug"]):
            t = triage(g, "Proposed"); t.update(split=split, model="Proposed", level="pair", org=o, drug=d); tri_rows.append(t)
        # error rate of each model on flagged vs unflagged (pooled)
        for model in ["Proposed", "LR-A", "GBT-A", "R1", "R1b"]:
            e = (w["y"].values != w[f"pred_{model}"].fillna(0).values); f = w["flag"].values.astype(bool)
            res.setdefault("error_rate_by_flag", []).append(dict(split=split, model=model, flagged_error=float(e[f].mean()), unflagged_error=float(e[~f].mean()),
                                                              n_flagged=int(f.sum()), n_unflagged=int((~f).sum())))
    tax = pd.DataFrame(tax_rows); tax.to_csv(out / "error_taxonomy.csv", index=False)
    tri = pd.DataFrame(tri_rows); tri.to_csv(out / "flag_triage.csv", index=False)
    pooled = tri[tri.level == "pooled"]
    res["triage_pooled"] = pooled.to_dict("records")
    pp = tri[(tri.level == "pair") & (tri.errors > 0) & (tri.flagged > 0)]
    res["triage_pair_summary"] = {s: dict(n_pairs=int(len(g)), median_workload=float(g.workload.median()), median_capture=float(g.capture.median()), median_lift=float(g.lift.median()),
                                          frac_pairs_lift_gt1=float((g.lift > 1).mean())) for s, g in pp.groupby("split")}
    # species x drug-class heatmap of the Proposed - LR-A gain
    df = pd.read_csv(out / "raw_results.csv"); rows = []
    for split in ["NOVEL", "TEMPORAL", "GROUP"]:
        d = df[(df.split == split) & df.model.isin(["Proposed", "LR-A"])].groupby(["org", "drug", "split_id", "model"]).ba.mean().groupby(["org", "drug", "model"]).mean().unstack()
        d["gain"] = d["Proposed"] - d["LR-A"]; d = d.reset_index(); d["drug_class"] = d.drug.map(d2c); d["split"] = split; rows.append(d)
    g = pd.concat(rows); g.to_csv(out / "gain_by_pair.csv", index=False)
    res["gain_by_class"] = {s: gg.groupby("drug_class").gain.agg(["mean", "count"]).round(4).reset_index().to_dict("records") for s, gg in g.groupby("split")}
    res["gain_by_species"] = {s: gg.groupby("org").gain.agg(["mean", "count"]).round(4).reset_index().to_dict("records") for s, gg in g.groupby("split")}
    json.dump(res, open(out / "error_analysis.json", "w"), indent=1, default=float)
    log("error analysis written")
    return res
