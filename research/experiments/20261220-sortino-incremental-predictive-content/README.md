# Sortino incremental predictive-content experiment

This standalone experiment asks whether a 60-return cross-sectional Sortino score contains information about future returns beyond trailing 60-day compounded momentum and realized volatility.

It is deliberately separate from the existing 366 × 366 Sortino lookback/holding-period matrix, its daily-rebalance and rebalance-frequency variants, and the synthetic-spread cash-overlay experiment. It does not update, overwrite, regenerate, or reinterpret any of their parameter results.

## Result at a glance

- Disposition: `TEST_COMPLETED_INCONCLUSIVE`.
- Five-day OOS screening partial Spearman IC: `0.01081`; 95% circular 40-day block-bootstrap CI `[-0.00544, 0.02712]`; centered two-sided p `0.1894`.
- Five-day OOS Sortino top-minus-bottom decile spread: `+0.6712%`; 95% CI `[-0.3073%, +1.7041%]`; p `0.2009`.
- Both intervals include zero. The primary hypothesis is not established.
- QA: pinned archive and all 1,180 candle-member hashes verified; independent scalar checks and future-data perturbation passed.

Read `PREREGISTRATION.md` for the frozen hypothesis, variables, split and decision rule; `results/RESULTS.md` for interpretation; `results/RESULTS.json` and `results/QA.json` for machine-readable outcomes and validation.

## Reproduction

Requires Python 3 and NumPy. Download the existing GitHub Actions acquisition artifact `16212166674` for run `48133793141` and verify SHA-256:

`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

Then run:

```bash
python -m unittest -v test_sortino_incremental_predictive_content.py
python sortino_incremental_predictive_content.py \\
  --archive /path/to/mexc-historical-acquisition-48133793141.zip \\
  --output-dir ./results
```

All generated outputs are written to the selected new experiment result directory. The full daily panel is distributed in the accompanying reproducibility bundle; GitHub stores the code, preregistration and concise summary outputs. The script contains no network, trading, scheduling or external-automation actions.

## Artifact map

- `PREREGISTRATION.md` — frozen experiment protocol.
- `sortino_incremental_predictive_content.py` — archive validator, factor calculations, date-level cross-sectional statistics, block bootstrap and report generation.
- `test_sortino_incremental_predictive_content.py` — deterministic feature, rank, endpoint, inference and no-lookahead tests.
- `results/DAILY_CROSS_SECTIONAL_PANEL.csv.gz` — complete date × horizon result panel, included in the companion bundle.
- `results/COVERAGE_SUMMARY.csv` — train/OOS availability and summary metrics.
- `results/BOOTSTRAP_SUMMARY.csv` — frozen 40-day circular block-bootstrap inference.
- `results/BLOCK_LENGTH_SENSITIVITY.csv` — post-hoc 20/40/60-day block-length robustness check.
- `results/UNIVERSE_COMPOSITION.csv` — retained raw catalogue labels.
- `results/RESULTS.md`, `RESULTS.json`, `QA.json` — human-readable report, structured results and validation evidence.

No existing result or parameter ledger is part of this experiment's output path.