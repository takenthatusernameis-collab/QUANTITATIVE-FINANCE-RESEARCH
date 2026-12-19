# Research specification — MEXC Sortino spread with daily target-weight rebalancing

**Experiment ID:** `20261219-sortino-daily-rebalance`  
**Baseline:** `20261218-sortino-spread-matrix`  
**Claim class:** same-sample strategy-construction sensitivity; not validated or executable alpha  
**Data mode:** offline replay of the exact pinned MEXC historical archive; no new exchange requests or live/paper trading.

## Why this is a distinct variant

The baseline already closes/reselects/re-sizes at each scheduled holding-period expiry. Re-running that same boundary rule would duplicate the baseline. This experiment instead isolates the effect of *within-block* weight maintenance.

The baseline selects one long and one short at the signal date, sizes them once by inverse volatility, and holds fixed contract quantities for the H-day block. This variant uses the same signal, selected pair, entry weights and H-day block, but rebalances the pair at every intervening daily open so the same target weights are restored against then-current NAV. It does not recompute the pair selection or target weights during the block.

## Frozen comparison contract

- Universe, source archive, daily open/close panel, signal rule, lookback range, holding range, signal formation start, entry timing and return calculation must match the baseline exactly.
- Evaluate every integer lookback 1–366 and holding period 1–366: exactly 133,956 parameter pairs.
- At each scheduled block boundary, select one distinct long (highest trailing raw long-direction Sortino) and one short (lowest trailing raw long-direction Sortino), using completed daily closes only.
- Enter at the next UTC daily open. Use the same entry inverse-sample-standard-deviation weights as the baseline. For a one-day lookback, use the baseline's absolute one-day-return proxy.
- Keep the selected pair and its entry target weights unchanged until the scheduled H-day expiry. Do not select or replace contracts between expiries.
- At each intervening daily open, reset long and short quote-notional targets to their original block weights of current portfolio NAV. The combined target gross exposure is 1.0× current NAV. The scheduled expiry open is excluded from within-block turnover because the next block replaces the pair there.
- Calculate each open-to-open portfolio return as target-long-weight × long contract return minus target-short-weight × short contract return. Linear and inverse contracts retain the baseline's quote-normalized price-return treatment.
- Record gross turnover from the absolute change in each leg's quote notional divided by post-return NAV. For inverse contracts, fixed face-value quote notional is used in the pre-rebalance exposure calculation; do not incorrectly scale it by the underlying price ratio.
- A missing selected entry stays in cash for that block. A missing required held price stops the path at the last measurable open without interpolation or substitution. Non-positive portfolio NAV is recorded as `NAV_EXHAUSTED`.
- Use the baseline's full-sample geometric annualized Sortino, CAGR, annualized volatility, cumulative return, maximum drawdown and minimum evidence floor. Compare every pair one-to-one with the committed baseline full-grid ledger.
- Publish the entire grid, the top evidence-eligible rows, the best daily equity curve, a block ledger, daily turnover diagnostics, paired baseline deltas, and a QA record.

## Interpretation and boundaries

This is a frictionless gross-return sensitivity. It does not include fees, spread, slippage, market impact, funding, borrow/financing, collateral conversion, exchange margin tiers or liquidation mechanics. Turnover diagnostics cover the within-block daily weight resets; scheduled pair close/reselection turnover is not included in that diagnostic. Do not describe the result as net performance.

All parameter combinations use the same historical sample previously explored by the baseline; the best row is selected from the same sample. This is not a pristine holdout, nested walk-forward test, or independent confirmation. Report selection and multiple-testing limits prominently.

The experiment must not modify the baseline's source, results, full-grid ledger, permanent OOS ledger, QA or workflow. It must not change schedules, external automation, permissions, or exchange state.
