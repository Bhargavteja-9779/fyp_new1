#!/usr/bin/env python3
"""Download NCBI Pathogen Detection AMR metadata and keep only isolates with S/I/R AST phenotypes.

Source: https://ftp.ncbi.nlm.nih.gov/pathogen/Results/<organism>/latest_snps/AMR/*.amr.metadata.tsv
(public domain US-government data). The file is streamed (never fully stored); rows whose
AST_phenotypes field contains at least one S/I/R call are written to data/raw/<organism>.ast.tsv.
A provenance record (source URL, PDG release, retrieval date, row counts) is written next to it.
"""
import sys, re, csv, io, json, subprocess, datetime, pathlib, urllib.request

BASE = "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/"
KEEP = ["#label", "target_acc", "biosample_acc", "asm_acc", "bioproject_acc", "collection_date",
        "target_creation_date", "sra_release_date", "geo_loc_name", "host", "isolation_source", "epi_type",
        "scientific_name", "serovar", "strain", "computed_types", "AST_phenotypes", "AMR_genotypes",
        "number_amr_genes", "amrfinder_version", "refgene_db_version", "asm_level", "asm_stats_length_bp"]
SIR = re.compile(r"=(R|S|I|SDD|NS)(,|$)")

def listing(url):
    html = urllib.request.urlopen(url, timeout=60).read().decode()
    return re.findall(r'href="([^"?/][^"]*)"', html)

def main(org, outdir):
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    amr_url = f"{BASE}{org}/latest_snps/AMR/"
    files = [f for f in listing(amr_url) if f.endswith(".amr.metadata.tsv")]
    if not files:
        print("no amr.metadata.tsv for", org); return
    url = amr_url + files[0]
    out = outdir / f"{org}.ast.tsv"
    n_total = n_kept = 0
    p = subprocess.Popen(["curl", "-s", "--fail", "-m", "3000", url], stdout=subprocess.PIPE)
    rd = io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace", newline="")
    hdr = rd.readline().rstrip("\n").split("\t")
    idx = {c: i for i, c in enumerate(hdr)}
    cols = [c for c in KEEP if c in idx]
    ia = idx["AST_phenotypes"]
    with open(out, "w") as fo:
        fo.write("\t".join(cols) + "\n")
        for line in rd:
            n_total += 1
            f = line.rstrip("\n").split("\t")
            if len(f) <= ia:
                continue
            a = f[ia].strip('"')
            if a != "NULL" and SIR.search(a):
                fo.write("\t".join(f[idx[c]] for c in cols) + "\n"); n_kept += 1
    p.wait()
    prov = dict(organism=org, source_url=url, retrieved_utc=datetime.datetime.utcnow().isoformat() + "Z",
                rows_total=n_total, rows_with_sir=n_kept, curl_exit=p.returncode)
    json.dump(prov, open(outdir / f"{org}.provenance.json", "w"), indent=1)
    print(json.dumps(prov), flush=True)

if __name__ == "__main__":
    for org in sys.argv[2:]:
        main(org, sys.argv[1])
