"""Decompress the committed raw-data snapshot (data/snapshot/*.gz) into data/raw/ so the pipeline can be re-run without network access.
NCBI Pathogen Detection 'latest' files change over time; the snapshot pins the exact files used for the reported results."""
import gzip, shutil, pathlib
root = pathlib.Path(__file__).resolve().parents[1]; src = root / "data" / "snapshot"; dst = root / "data" / "raw"; dst.mkdir(parents=True, exist_ok=True)
for f in sorted(src.glob("*.gz")):
    with gzip.open(f, "rb") as i, open(dst / f.name[:-3], "wb") as o: shutil.copyfileobj(i, o)
for f in src.glob("*.json"): shutil.copy(f, dst / f.name)
print("restored", len(list(dst.glob('*'))), "files to", dst)
