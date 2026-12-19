# MEXC Sortino spread — rebalance frequency comparison

This experiment compares intrablock target-weight reset intervals while keeping the Sortino signal, selected long/short pair and scheduled holding-period expiry unchanged.

## Tested cadences

No intrablock reset, then 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 days.

Between resets, long and short weights drift with their respective price moves. At a reset, target inverse-volatility weights are restored to the same proportions of current NAV. Signals are not recomputed between scheduled holding-period expiries.

## Paired data and reuse

The fixed-quantity and daily-rebalanced 366 × 366 grids are reused only after exact SHA-256 and 133,956-unique-pair checks. The remaining ten cadences are newly evaluated over the same pinned MEXC archive. No new exchange requests are made.

## Key outputs

- RESULTS.md — cadence leaders and interpretation limits.
- RESULTS.json — machine-readable cadence summaries.
- FREQUENCY_COMPARISON.csv — independently optimized leader per cadence.
- MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv — cadence comparison at the same five parameter pairs.
- TOP_100_PER_FREQUENCY.csv — top 100 evidence-eligible rows per cadence.
- frequency-NNNd/GRID_RESULTS.csv.gz — complete grid for each newly computed cadence.
- frequency-NNNd/BEST_EQUITY_CURVE.csv, BEST_TURNOVER.csv and BEST_BLOCK_LEDGER.csv — the cadence leader's path and diagnostics.
- QA.json — source hashes, complete-grid counts and artifact hashes.

The full-sample winning configuration at each cadence is selected from the same historical data. These are sensitivity results, not independent OOS confirmation. Turnover is reported but not converted into costs; the study excludes fees, spreads, slippage, funding, financing, margin and liquidation mechanics.

See PREREGISTRATION.md for the frozen test protocol.
