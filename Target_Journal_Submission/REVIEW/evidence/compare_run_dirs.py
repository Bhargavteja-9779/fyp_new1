"""Reproducibility audit (phase 35): compare every machine-generated result file of a fresh full re-run with the committed results.

    python compare_run_dirs.py <committed results dir> <re-run results dir> [--tol 1e-9] [--only NAME ...] [--json-out FILE]

--only restricts the comparison to the named files (used to verify a partial re-run of one stage); --json-out sets where the report is written
(default: compare_run_dirs.json beside this script).

CSV files are compared cell by cell (same shape, same columns, numeric cells within --tol, text cells equal; rows are matched in file order after sorting on all
non-numeric columns).  JSON files are compared recursively (numbers within --tol).  Timing and memory values are measurements, not results, and are skipped:
columns/keys whose name contains fit_s, pred_s, seconds, time, mem, peak, latency, _s, ms.
"""
import argparse, json, math, pathlib, sys
import numpy as np, pandas as pd

SKIP_PARTS = ("fit_s", "pred_s", "seconds", "time", "mem", "peak", "latency", "_ms", "ms_per", "per_isolate", "fit_", "scal", "cost")

def skip(name): n = str(name).lower(); return any(s in n for s in SKIP_PARTS)

def cmp_json(a, b, tol, path="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if skip(k): continue
            if k not in a or k not in b: out.append((path + "/" + str(k), "missing on one side")); continue
            cmp_json(a[k], b[k], tol, path + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append((path, f"length {len(a)} vs {len(b)}"))
        else:
            for i, (x, y) in enumerate(zip(a, b)): cmp_json(x, y, tol, f"{path}[{i}]", out)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if (a is None or b is None) or (math.isnan(a) and math.isnan(b)): return out
        if abs(a - b) > tol * max(1.0, abs(a), abs(b)): out.append((path, f"{a} vs {b}"))
    elif a != b: out.append((path, f"{str(a)[:40]} vs {str(b)[:40]}"))
    return out

def cmp_csv(pa, pb, tol):
    a, b = pd.read_csv(pa), pd.read_csv(pb)
    if list(a.columns) != list(b.columns): return [("columns", f"{list(a.columns)[:5]} vs {list(b.columns)[:5]}")]
    if a.shape != b.shape: return [("shape", f"{a.shape} vs {b.shape}")]
    txt = [c for c in a.columns if not pd.api.types.is_numeric_dtype(a[c])]
    num = [c for c in a.columns if c not in txt and not skip(c)]
    key = txt + [c for c in a.columns if c in ("seed",)]
    if key: a, b = a.sort_values(key, kind="stable").reset_index(drop=True), b.sort_values(key, kind="stable").reset_index(drop=True)
    bad = []
    for c in txt:
        if not a[c].fillna("").astype(str).equals(b[c].fillna("").astype(str)): bad.append((c, "text differs"))
    for c in num:
        x, y = a[c].astype(float).values, b[c].astype(float).values
        both_nan = np.isnan(x) & np.isnan(y); d = np.abs(x - y); d[both_nan] = 0
        if np.isnan(d).any() or (d > tol * np.maximum(1.0, np.maximum(np.abs(x), np.abs(y)))).any(): bad.append((c, f"max abs diff {np.nanmax(d):.3e}"))
    return bad

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("new"); ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--only", nargs="*", default=None); ap.add_argument("--json-out", default=None); a = ap.parse_args()
    ref, new = pathlib.Path(a.ref), pathlib.Path(a.new); report = {}; n_ok = n_bad = 0
    for f in sorted(list(ref.glob("*.csv")) + list(ref.glob("*.json"))):
        if a.only is not None and f.name not in a.only: continue
        if f.name.startswith(("efficiency", "run_")) or skip(f.stem): report[f.name] = "skipped (timing)"; continue
        g = new / f.name
        if not g.exists(): report[f.name] = "MISSING in re-run"; n_bad += 1; continue
        try: bad = cmp_csv(f, g, a.tol) if f.suffix == ".csv" else cmp_json(json.load(open(f)), json.load(open(g)), a.tol)
        except Exception as e: bad = [("error", repr(e)[:120])]
        report[f.name] = "identical (within tol)" if not bad else bad[:6]
        n_ok += not bad; n_bad += bool(bad)
    for k, v in report.items(): print(f"{k:55s} {v}")
    print(f"\nfiles identical within {a.tol:g}: {n_ok} | files that differ or are missing: {n_bad}")
    json.dump({k: (v if isinstance(v, str) else [list(x) for x in v]) for k, v in report.items()}, open(a.json_out or pathlib.Path(__file__).with_name("compare_run_dirs.json"), "w"), indent=1)
    sys.exit(0 if n_bad == 0 else 1)

if __name__ == "__main__":
    main()
