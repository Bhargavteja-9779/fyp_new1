"""Compare two predictions.parquet files (the per-isolate seed-0 predictions that E4 reads) after sorting; compare_run_dirs.py handles only CSV and JSON.
Usage: python compare_predictions_parquet.py COMMITTED.parquet RERUN.parquet [--tol 1e-9]   -> prints and writes predictions_parquet_comparison.json beside this script."""
import json, pathlib, sys
import pandas as pd
a_path, b_path = sys.argv[1], sys.argv[2]; tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 1e-9
a, b = pd.read_parquet(a_path), pd.read_parquet(b_path)
res = dict(rows_a=int(len(a)), rows_b=int(len(b)), same_columns=list(a.columns) == list(b.columns))
a = a.sort_values(list(a.columns)).reset_index(drop=True); b = b.sort_values(list(b.columns)).reset_index(drop=True)
try: pd.testing.assert_frame_equal(a, b, check_exact=False, atol=tol); res["identical_within_tol"] = True
except AssertionError as e: res["identical_within_tol"] = False; res["detail"] = str(e)[:300]
res["tol"] = tol
json.dump(res, open(pathlib.Path(__file__).with_name("predictions_parquet_comparison.json"), "w"), indent=1); print(json.dumps(res))
