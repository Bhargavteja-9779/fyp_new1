#!/usr/bin/env python3
"""Build analysis-ready tables from the raw Pathogen Detection extracts.

Per species this writes data/processed/<org>.isolates.pkl.gz (one row per unique genome) and
data/processed/<org>.labels.pkl.gz (long format: target_acc, drug, y) and a dataset audit (JSON).

Cleaning / leakage-control decisions (fixed a priori, see experiments/PROTOCOL.md):
  * duplicate assemblies (same asm_acc registered under several isolate IDs) and duplicate BioSamples are
    collapsed to the first record -> prevents identical genomes appearing on both sides of a split;
  * AST calls: R -> 1, S -> 0; I / SDD / DD / NS / ND are excluded from the primary label (they are not
    unambiguous susceptibility/resistance calls); a sensitivity analysis can merge I into R;
  * the same drug may be reported more than once for an isolate -> kept only if calls agree, else dropped;
  * year = year of collection_date (fallback: none -> excluded from temporal splits only);
  * group = Pathogen Detection SNP cluster (PDS) accession; unclustered isolates form singleton groups.
"""
import sys, json, re, pathlib, gzip
import pandas as pd, numpy as np

SIR_MAP = {"R": 1, "S": 0}
DROP_STATES = {"I", "SDD", "DD", "NS", "ND"}

def parse_ast(s):
    out = {}
    if not isinstance(s, str): return out
    bad = set()
    for t in s.strip('"').split(","):
        if "=" not in t: continue
        d, v = t.rsplit("=", 1)
        d = d.strip().lower(); v = v.strip().upper()
        if v in SIR_MAP:
            if d in out and out[d] != SIR_MAP[v]: bad.add(d)
            out[d] = SIR_MAP[v]
        elif v in DROP_STATES:
            out.setdefault("__non_sr__" + d, v)
    return {k: v for k, v in out.items() if k not in bad and not k.startswith("__")}

def parse_tokens(s):
    if not isinstance(s, str) or s in ("NULL", ""): return []
    return [t for t in s.strip('"').split(",") if t]

def build(org, raw_dir, out_dir):
    raw = pd.read_csv(f"{raw_dir}/{org}.ast.tsv", sep="\t", dtype=str, na_values=["NULL"], keep_default_na=False)
    audit = {"organism": org, "raw_rows": len(raw)}
    raw = raw.drop_duplicates("asm_acc", keep="first") if raw.asm_acc.notna().all() else \
          pd.concat([raw[raw.asm_acc.isna()], raw[raw.asm_acc.notna()].drop_duplicates("asm_acc", keep="first")])
    audit["after_dedup_asm"] = len(raw)
    raw = raw.drop_duplicates("biosample_acc", keep="first")
    audit["after_dedup_biosample"] = len(raw)
    cl = pd.read_csv(f"{raw_dir}/{org}.all_isolates.tsv", sep="\t", dtype=str, na_values=["NULL"], keep_default_na=False)[["target_acc", "PDS_acc"]]
    raw = raw.merge(cl, on="target_acc", how="left")
    raw["group"] = raw["PDS_acc"].fillna("SINGLETON_" + raw["target_acc"])
    audit["frac_in_snp_cluster"] = float(raw.PDS_acc.notna().mean())
    raw["year"] = pd.to_datetime(raw["collection_date"], errors="coerce", format="mixed").dt.year
    raw["tokens"] = raw["AMR_genotypes"].map(parse_tokens)
    if org == "Salmonella":
        raw["serovar_c"] = raw["computed_types"].str.extract(r"serotype=([^,\"]+)")[0].fillna(raw["serovar"])
    else:
        raw["serovar_c"] = np.nan
    iso = raw[["target_acc", "biosample_acc", "asm_acc", "bioproject_acc", "year", "epi_type", "host", "geo_loc_name",
               "isolation_source", "group", "serovar_c", "refgene_db_version", "tokens"]].reset_index(drop=True)
    rows = []
    for acc, a in zip(raw.target_acc, raw.AST_phenotypes):
        for d, y in parse_ast(a).items(): rows.append((acc, d, y))
    lab = pd.DataFrame(rows, columns=["target_acc", "drug", "y"])
    audit.update(isolates=len(iso), labels=len(lab), drugs=int(lab.drug.nunique()))
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    iso.to_pickle(out / f"{org}.isolates.pkl.gz"); lab.to_pickle(out / f"{org}.labels.pkl.gz")
    json.dump(audit, open(out / f"{org}.audit.json", "w"), indent=1)
    return audit

if __name__ == "__main__":
    raw_dir, out_dir = sys.argv[1], sys.argv[2]
    for org in sys.argv[3:]:
        print(json.dumps(build(org, raw_dir, out_dir)), flush=True)
