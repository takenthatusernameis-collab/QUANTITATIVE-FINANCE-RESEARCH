# MEXC Sortino spread matrix experiment

This folder contains the full reproducible 366 × 366 backtest of a single-contract long/short MEXC perpetual spread: one raw-highest Sortino long, one raw-lowest Sortino short, **inverse-volatility entry weights totaling 1.0× initial gross exposure**, and fixed contract quantities held until scheduled expiry. The long and short entry allocations are not required to be equal. After entry, gross/net exposure and leverage relative to current NAV may drift freely; no exposure-triggered rebalance or early exit is permitted.

## Main results

- [Results and limitations](RESULTS.md)
- [Machine-readable results](RESULTS.json)
- [Full 133,956-combination results](GRID_RESULTS.csv.gz)
- [366 × 366 geometric Sortino matrix](SORTINO_MATRIX.csv)
- [366 × 366 status matrix](STATUS_MATRIX.csv)
- [Best evidence-eligible equity curve](BEST_EQUITY_CURVE.csv) and [plot](BEST_EQUITY_CURVE.png)
- [Raw all-defined Sortino leaderboard winner (evidence status shown in the report)](BEST_RAW_SORTINO_EQUITY_CURVE.csv) and [plot](BEST_RAW_SORTINO_EQUITY_CURVE.png)
- [Raw and eligible top-100 leaderboards](TOP_100_ALL_DEFINED.csv), [eligible top 100](TOP_100_ELIGIBLE.csv)
- [Independent reproduction](INDEPENDENT_REPRODUCTION.json)
- [Final QA](FINAL_QA.json)
- [Specification](PREREGISTRATION.md), [method references and safety boundaries](METHODS_AND_REFERENCE_INSPIRATION.md), and [task closure](TASK_CLOSURE.md)

## Reproduction

Portfolio configurations are ranked by geometric annualized Sortino (CAGR divided by annualized downside deviation); conventional arithmetic Sortino is retained as a diagnostic. Asset selection continues to use the original raw long-direction Sortino rule. The source scripts are stored in the repository's `research/experiments/20261218-sortino-spread-matrix/` directory. They require Python, NumPy, and optionally Numba for faster deterministic execution. The source archive is the existing GitHub Actions acquisition artifact `16212166674` with SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; no new MEXC request is necessary while that artifact remains available.

```bash
python -m unittest -v research/experiments/20261218-sortino-spread-matrix/test_sortino_spread_matrix.py
python research/experiments/20261218-sortino-spread-matrix/sortino_spread_matrix.py --archive /path/to/mexc-historical-acquisition-48133793141.zip --output-dir research/experiments/20261218-sortino-spread-matrix
python research/experiments/20261218-sortino-spread-matrix/independent_reproduce.py --archive /path/to/mexc-historical-acquisition-48133793141.zip --results-dir research/experiments/20261218-sortino-spread-matrix
python research/experiments/20261218-sortino-spread-matrix/validate_outputs.py --results-dir research/experiments/20261218-sortino-spread-matrix
```

The run writes one atomic JSON checkpoint per completed lookback under `.lookback_checkpoints/`. An interrupted run resumes from the last verified lookback; the temporary checkpoint directory is removed after successful result generation. A path is marked `NAV_EXHAUSTED` only if portfolio NAV reaches zero or below, and a held-price data gap censors the path; ordinary exposure drift does not close positions. The final results are historical research evidence only and are not an execution or trading system.


## Permanent chronological OOS results ledger

- `OOS_GRID_RESULTS.csv` is the permanent, canonical full-grid ledger for this experiment. It contains all 133,956 lookback/holding-period combinations and their training and out-of-sample summary metrics.
- Treat this file as the source of truth for subsequent ranking, filtering, and derived-metric analysis. Recalculate metrics from the saved columns without rerunning the historical backtest whenever those columns are sufficient.
- The ledger and its matching `OOS_QA.json` are retained on `main`. Routine changes to presentation or ranking logic must not overwrite or regenerate the ledger.
- The GitHub Actions workflow reuses a validated ledger when its QA report matches the pinned source archive. To deliberately regenerate the backtest, manually dispatch the workflow with `force_recompute=true`; use this only when the underlying source data or simulation methodology has intentionally changed. A regenerated ledger must pass the full validation and publication checks.
- Keep the source archive SHA-256, observation window, universe count, row count, and validation status in `OOS_QA.json` so the ledger remains traceable and reproducible.
