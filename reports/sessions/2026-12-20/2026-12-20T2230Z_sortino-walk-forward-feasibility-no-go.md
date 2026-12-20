# Sortino chronological walk-forward — feasibility no-go

**Date:** 2026-12-20  
**Previous assignment:** [issue #146](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/146)  
**Conditional successor:** [issue #154](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/154)  
**Baseline main:** `254fa726cdd0c4e65562810eb2c44d3fac2342a2`

## Decision

**NO-GO on the current pinned archive.** No walk-forward backtest was run, no OOS outcome was inspected, and no existing single-holdout or full-sample result was modified.

## Evidence reconciled

- Pinned artifact: run 48133793141 / artifact 16212166674.
- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Full sample: 1,800 daily observations, 2022-01-04 through 2026-12-08.
- Existing single-holdout QA: 705 OOS observations, 2025-01-03 through 2026-12-08; this is not multi-fold walk-forward.
- Existing full-sample 366×366 result and the single-holdout ledger were left unchanged.

## Pre-outcome feasibility protocol

The assignment covers every integer lookback and holding period from 1 to 366 days. To prevent the longest-holding configurations from being selected on one annual training outcome, the feasibility protocol requires two complete sequential 366-day training holding blocks before the first test fold, after a 366-day signal warm-up. It also requires two sequential, non-overlapping 366-day OOS windows so that multiple folds are genuine and the longest holding period can complete in each fold.

Necessary minimum:
- Signal warm-up: 366 daily observations.
- Training outcomes: 2 × 366 = 732 observations.
- OOS test outcomes: 2 × 366 = 732 observations.
- **Total: 1,830 observations.**

Available: 1,800. Shortfall: **30 daily observations**, before accounting for per-symbol ragged histories and invalid/missing bars. The existing single-holdout window has 705 observations, 27 fewer than the 732 needed for two full 366-day test windows even if training requirements were ignored.

This lower bound is necessary, not sufficient. A future archive must also pass exact cohort identity, source hash, member hash, and per-symbol coverage checks. Shortening folds, truncating 366-day configurations, allowing overlapping test windows, or reducing training to one annual block would weaken the frozen scientific objective; none was done.

## What was not done

- No new MEXC requests, API probes or future data capture.
- No workflow dispatch or workflow configuration/permission change.
- No paper/mock/live trading, capital deployment or schedule/automation change.
- No protected-panel access.
- No code, full-sample result, or single-holdout output was altered.
- No validator or CI pass is claimed for this documentation-only decision.

## Successor

Conditional retry is parked under [issue #154](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/154) and `research/tasks/QFR-SORTINO-WALK-FORWARD-CONDITIONAL-RETRY-2026-12-20.md`. It may proceed only if an already-authorized pinned archive is available with at least 1,830 consecutive daily dates and sufficient verified history for the exact 1,180-contract cohort. No new MEXC requests are authorized by that task.

Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. No validated/promotable trading alpha is established.
