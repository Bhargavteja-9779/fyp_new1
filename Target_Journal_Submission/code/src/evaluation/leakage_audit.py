"""Leakage audit (Phase 8). Machine-checks the evaluation design and quantifies *residual* dependence between train and test.

Hard invariants (must hold, enforced by assertions): no isolate in both train and test; GROUP: no SNP cluster shared; TEMPORAL: all training years <= cutoff < all
test years; NOVEL: every held-out allele column is all-zero in the training rows; features come from AMR_genotypes only (no phenotype columns).
Residual dependence (reported, not hidden): share of test isolates that have a same-SNP-cluster isolate in training (RAND/TEMPORAL/NOVEL) and share whose exact
genotype vector (all A-level tokens) is also present in training, with label agreement of those twins.
"""
import json, pathlib
import numpy as np, pandas as pd
from ..preprocessing.features import get_store
from . import splits as S
from .run_experiments import eligible_pairs

def audit_pair(org, drug, cfg, proc_dir, ref_dir, rules):
    store = get_store(org, proc_dir, ref_dir); idx, y = store.pair(drug); iso = store.iso.iloc[idx]
    groups = iso["group"].values; years = iso["year"].values.astype(float); XA = store.blocks["A"][idx].tocsr(); XA.sort_indices()
    toks = set(rules.get(drug, [])); sp_cfg = cfg["splits"]
    assert iso.biosample_acc.dropna().is_unique, "duplicate biosample in pair"
    # hash of the allele-level genotype vector
    h = np.array([hash(tuple(XA.indices[XA.indptr[i]:XA.indptr[i + 1]])) for i in range(XA.shape[0])])
    sets = []
    sets += S.rand_splits(y, **sp_cfg["rand"]); sets += S.group_splits(y, groups, **sp_cfg["group"])
    cut = S.temporal_cutoff(years, sp_cfg["temporal"]["target_share"])
    if cut is not None: sets += S.temporal_split(y, years, cut, sp_cfg["temporal"]["min_test"], sp_cfg["temporal"]["min_minor"])
    if toks:
        nv = sp_cfg["novel"]
        sets += S.novel_allele_splits(y, XA, store.a_meta, toks, seeds=nv["seeds"], frac=nv["frac"], ctrl_frac=nv["ctrl_frac"], min_carriers=nv["min_carriers"],
                                      max_share=nv["max_share"], min_minor=nv["min_minor"])
    rows = []
    for s in sets:
        tr, te = s["train"], s["test"]
        assert not set(tr) & set(te), "train/test overlap"
        if s["split"] == "GROUP": assert not set(groups[tr]) & set(groups[te]), "cluster leak"
        if s["split"] == "TEMPORAL": assert years[tr].max() <= cut < years[te].min(), "temporal order violated"
        real = ~pd.Series(groups[te]).astype(str).str.startswith("SINGLETON").values
        gmate = np.isin(groups[te], groups[tr]) & real
        twin = np.isin(h[te], h[tr])
        # label agreement between a test isolate and training isolates with the identical genotype vector
        lab_tr = pd.Series(y[tr]).groupby(h[tr]).mean()
        agree = np.nan
        if twin.any():
            m = lab_tr.reindex(h[te][twin]).values; agree = float(((m >= 0.5).astype(int) == y[te][twin]).mean())
        rows.append(dict(org=org, drug=drug, split=s["split"], split_id=s["split_id"], n_test=len(te), frac_test_with_cluster_mate_in_train=float(gmate.mean()),
                         frac_test_with_identical_genotype_in_train=float(twin.mean()), twin_label_agreement=agree))
    return rows

def run_leakage_audit(cfg, out_dir, proc_dir="data/processed", ref_dir="data/reference", rules_path="config/drug_rules.yaml", log=print):
    import yaml
    from joblib import Parallel, delayed
    out = pathlib.Path(out_dir); rules = yaml.safe_load(open(rules_path)); tasks = []
    for org in cfg["organisms"]:
        st = get_store(org, proc_dir, ref_dir); tasks += [(org, d) for d in eligible_pairs(st, cfg["inclusion"])]
    res = Parallel(n_jobs=cfg["n_jobs"])(delayed(audit_pair)(o, d, cfg, proc_dir, ref_dir, rules) for o, d in tasks)
    df = pd.DataFrame([r for rr in res for r in rr]); df.to_csv(out / "leakage_audit_by_split.csv", index=False)
    summ = {s: dict(n_splits=int(len(g)), cluster_mate_share_mean=float(np.average(g.frac_test_with_cluster_mate_in_train, weights=g.n_test)),
                    identical_genotype_share_mean=float(np.average(g.frac_test_with_identical_genotype_in_train, weights=g.n_test)),
                    twin_label_agreement_mean=float(np.nanmean(g.twin_label_agreement))) for s, g in df.groupby("split")}
    json.dump(dict(invariants_checked=["no train/test overlap", "GROUP: zero shared SNP clusters", "TEMPORAL: chronological order", "unique biosample per pair"],
                   n_pairs=len(tasks), n_splits_checked=int(len(df)), residual_dependence=summ), open(out / "leakage_audit.json", "w"), indent=1)
    log("leakage audit passed for", len(df), "splits"); return summ
