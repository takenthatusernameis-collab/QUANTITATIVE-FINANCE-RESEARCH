# OOS Results Ledger Policy

## Permanent source of truth

`OOS_GRID_RESULTS.csv` is the canonical, version-controlled results ledger for this experiment.

- It contains the complete 366 × 366 parameter grid (133,956 unique lookback/holding-period pairs), not only a selected or ranked subset.
- It stores the computed training and out-of-sample metrics for every evaluated pair.
- The Git history on `main` is the durable version history. Do not replace this ledger with a top-N export, filtered view, or newly calculated single-metric ranking.
- Downstream analysis should read this CSV and calculate requested rankings, ratios, filters, and composite metrics from its stored columns. A new ranking must not trigger the expensive backtest.
- Regenerate the ledger only when the underlying experiment implementation, source archive, or evaluation protocol intentionally changes. Record the new source archive hash and protocol in `OOS_QA.json`, and preserve the prior version through Git history.
- Any regeneration must publish the full grid and QA report together. Verify 133,956 data rows, 133,956 unique parameter pairs, and the expected source archive hash before treating the new ledger as valid.

## Current canonical files

- `OOS_GRID_RESULTS.csv` — full-grid metrics ledger; canonical source for flexible re-analysis.
- `OOS_QA.json` — validation status, source archive hash, periods, eligibility rules, and protocol.
- `OOS_SORTINO_MATRIX.csv` — convenient Sortino matrix view.
- `OOS_TOP_100_ELIGIBLE.csv` — descriptive OOS shortlist.
- `TRAINING_SELECTED_OOS_TOP_100.csv` — training-selected shortlist.
- `TRAINING_SELECTED_OOS_TOP_100_ROI_VOL.csv` — one derived ranking, not a replacement for the ledger.

The workflow must commit and verify `OOS_GRID_RESULTS.csv` on `main` alongside the QA report and derived outputs. ChatGPT or other analysis clients should retrieve the canonical CSV and perform inexpensive downstream calculations locally.
