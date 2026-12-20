# Sortino incremental predictive-content experiment

This experiment asks whether a 60-return cross-sectional Sortino score contains information about future returns beyond trailing 60-day compounded momentum and realized volatility.

It is deliberately separate from the existing 366 × 366 Sortino lookback/holding-period matrix, its daily-rebalance and rebalance-frequency variants, and the synthetic-spread cash-overlay experiment. It does not update, overwrite, regenerate, or reinterpret any of their parameter results.

## Result at a glance

- Disposition: `TEST_COMPLETED_INCONCLUSIVE`.
- Five-day OOS screening partial Spearman IC: `0.01081`; 95% circular 40-day block-bootstrap CI `[-0.00544, 0.02712]`; centered two-sided p `0.1894`.
- Five-day OOS Sortino top-minus-bottom decile spread: `+0.6712%`; 95% CI `[-0.3073%, +1.7041%]`; p `0.2009`.
- Both intervals include zero. The primary hypothesis is not established.
- QA: pinned archive and all 1,180 candle-member hashes verified; independent scalar checks and future-data perturbation passed.

Read `PREREGISTRATION.md` for the frozen hypothesis, variables, split and decision rule; `results/RESULTS.md` for interpretation; `results/QA.json` and the CSV summaries for validation and coverage evidence.

## Reproducibility

The companion executable research bundle contains the complete Python implementation, seven deterministic unit tests, pinned-source manifest, full 5,380-row daily panel, machine-readable results and QA hashes. The Git repository holds the preregistration, final report and concise outcome summary. The bundle is attached separately in the conversation accompanying this change; its archive input is the immutable GitHub Actions artifact `16212166674` from run `48133793141`, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

The executable source has no network, trading, scheduling or external-automation actions. It writes only to the selected experiment output directory.

## Method summary

- All 1,180 perpetual instruments in the pinned catalogue snapshot; no category or quote-currency exclusions.
- Formation features use 60 consecutive observed daily close-to-close returns: zero-target Sortino, compounded momentum and sample realized volatility.
- Outcome labels use point-to-point close returns at 1, 5 and 20 calendar days; endpoints must exist and no filling or interpolation is performed.
- Primary metric is date-level partial Spearman IC between Sortino and five-day forward-return ranks, controlling for momentum and log-volatility ranks.
- Training: 2022-01-02 through 2024-12-31. OOS screening: 2025-01-01 through 2026-11-18.
- Inference: 2,000-replicate circular moving-block bootstrap, 40-day blocks and fixed seed 20261220. 20/60-day block-length alternatives are reported as post-hoc sensitivity only.

The OOS window is a screening split, not a pristine untouched holdout. The universe is a current-catalogue survivor cohort, not a historically complete listing/delisting panel. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. This is a forecast diagnostic, not trading alpha or a portfolio backtest.

## Committed files

- `PREREGISTRATION.md` — frozen hypothesis, method and decision rule.
- `results/RESULTS.md` — full human-readable interpretation and statistics.
- `results/QA.json` — archive/member integrity, independent scalar reproduction and look-ahead QA.
- `results/COVERAGE_SUMMARY.csv` — train/OOS availability and factor statistics.
- `results/BOOTSTRAP_SUMMARY.csv` — preregistered 40-day inference.
- `results/BLOCK_LENGTH_SENSITIVITY.csv` — 20/40/60-day robustness check.

No existing result or parameter ledger is part of this experiment's output path.