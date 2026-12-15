# Deviations, debugging disclosures and post-freeze changes

This file is append-only. It records everything that happened after `PROTOCOL.md` was frozen (commit `da6e317`) that could
affect the interpretation of results.

## D1. Debugging runs seen before the full run (disclosure)
* While writing the experiment runner, one **quick-mode** smoke test was executed on a single pair (*Salmonella* – ciprofloxacin)
  and its summary metrics were printed to the console. A second timing run on *E. coli* – ciprofloxacin (used only to size the
  compute budget) was executed with the full configuration; its per-model fit times were inspected, accuracy metrics were not examined.
* These two pairs are part of the confirmatory set. No model, hyper-parameter, split rule or feature definition was selected
  on the basis of those numbers. The only changes made after those runs were the unit tests in `tests/` and `run_all.py`.
* Hyper-parameters (C = 1, p = 0.3, K = 5, LightGBM/RF/MLP settings) were fixed in the protocol and were **not tuned**.

## D2. Data snapshot
* NCBI Pathogen Detection "latest_snps" files move over time. The retrieval date (2026-12-15) and file provenance are in
  `data/raw/*.provenance.json`. Compressed raw snapshots are committed under `data/snapshot/` so results can be re-derived exactly.

## D3. Changes after the freeze
(none yet – append here with date, reason, and whether the change was made before or after seeing confirmatory results)

### D3.1 (2026-12-15, before any confirmatory result was inspected)
The a-priori rule table `config/drug_rules.yaml` omitted the single-agent drug `trimethoprim` (only the combination
`trimethoprim-sulfamethoxazole` was listed). The omission was noticed while enumerating eligible drugs, i.e. before the main
run finished and before any output was read. The entry `trimethoprim: [TRIMETHOPRIM]` was added. The running main job had already
loaded the old table, so the affected pair(s) (rule baseline R1 and the NOVEL split need the tokens) are re-run after the main job
and their rows replace the earlier rows (`run_all.py --stages main_fix`). No other row is touched.
