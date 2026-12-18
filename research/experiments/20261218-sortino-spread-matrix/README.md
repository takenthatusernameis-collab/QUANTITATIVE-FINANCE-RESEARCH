# MEXC Sortino spread matrix experiment

This folder contains the full reproducible 366 × 366 backtest of a single-contract long/short MEXC perpetual spread, with one raw-highest Sortino long, one raw-lowest Sortino short, inverse-volatility entry sizing, fixed contract quantities during each scheduled holding block, and **no exposure-based forced exit or rebalancing**.

## Entry sizing and holding rule

At each scheduled entry, allocate **1.0× the portfolio's starting equity in total gross notional**, split between the selected long and short in proportion to their inverse realized volatilities. The allocations need not be equal or dollar-neutral. Convert each initial notional allocation into a fixed contract quantity at the observed entry open and keep those quantities unchanged until the scheduled holding-period expiry.

Do not re-scale either leg to current NAV, do not rebalance weights, and do not close positions merely because gross exposure/current NAV exceeds 1.0× as prices and equity drift. This is intentionally allowed drift, not a 1.0× current-equity cap. The historical price-P&L simulation does not model exchange margin, maintenance margin, collateral constraints, or liquidation; extreme drawdowns and leverage drift must therefore be interpreted as research diagnostics, not as evidence of executable survival.

## Main results

- [Results and limitations](RESULTS.md)
- [Machine-readable results](RESULTS.json)
- [Full 133,956-combination results](GRID_RESULTS.csv.gz)
- [366 × 366 Sortino matrix](SORTINO_MATRIX.csv)
- [366 × 366 status matrix](STATUS_MATRIX.csv)
- [Best evidence-eligible equity curve](BEST_EQUITY_CURVE.csv) and [plot](BEST_EQUITY_CURVE.png)
- [Raw Sortino leaderboard winner](BEST_RAW_SORTINO_EQUITY_CURVE.csv) and [plot](BEST_RAW_SORTINO_EQUITY_CURVE.png)
- [Top-100 raw and eligible leaderboards](TOP_100_ALL_DEFINED.csv), [eligible top 100](TOP_100_ELIGIBLE.csv)
- [Independent reproduction](INDEPENDENT_REPRODUCTION.json)
- [Final QA](FINAL_QA.json)
- [Specification](PREREGISTRATION.md), [method references and safety boundaries](METHODS_AND_REFERENCE_INSPIRATION.md), and [task closure](TASK_CLOSURE.md)

## Reproduction

The clean-room workflow extracts the hashable source bundle retained under `source-bundle/`, runs deterministic tests, and reuses the existing pinned MEXC acquisition artifact `16212166674` (SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`). No new exchange acquisition is needed while that artifact remains available.

The output includes each of the 133,956 parameter rows, the two 366 × 366 matrices, equity curves, rebalance ledgers, a heatmap, independent scalar reconstruction, and final QA. An interrupted full run can resume from verified per-lookback checkpoints. This is historical research, not a trading or execution system.
