#!/usr/bin/env python3
"""Download NCBI Pathogen Detection SNP-cluster membership (target_acc -> PDS cluster accession).

Pathogen Detection PDS clusters are single-linkage SNP clusters (isolates within a small core-genome SNP
distance); they are used here as *groups* for leakage-controlled splitting, never as model features.
"""
import sys, re, json, subprocess, pathlib, datetime, urllib.request
BASE = "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/"
def listing(url):
    html = urllib.request.urlopen(url, timeout=60).read().decode()
    return re.findall(r'href="([^"?/][^"]*)"', html)
def main(outdir, orgs):
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    for org in orgs:
        url = f"{BASE}{org}/latest_snps/Clusters/"
        f = [x for x in listing(url) if x.endswith(".reference_target.all_isolates.tsv")]
        if not f:
            print("no cluster file", org); continue
        dst = outdir / f"{org}.all_isolates.tsv"
        subprocess.run(["curl", "-s", "--fail", "-m", "1500", "-o", str(dst), url + f[0]], check=True)
        json.dump({"organism": org, "source_url": url + f[0], "retrieved_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()},
                  open(outdir / f"{org}.clusters.provenance.json", "w"), indent=1)
        print(org, f[0], dst.stat().st_size, flush=True)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
