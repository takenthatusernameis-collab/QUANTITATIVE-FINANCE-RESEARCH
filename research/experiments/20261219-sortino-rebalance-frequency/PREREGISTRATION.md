# Research specification — Sortino spread rebalance-frequency comparison

**Experiment ID:** 20261219-sortino-rebalance-frequency  
**Baselines:** 20261218-sortino-spread-matrix (fixed quantities) and 20261219-sortino-daily-rebalance (daily target resets)  
**Claim class:** same-sample rebalance-frequency sensitivity; not validated or executable alpha  
**Data mode:** exact pinned MEXC archive, offline replay only.

## Question

How does the interval between intrablock target-weight resets affect the historical performance, drawdown, volatility and turnover of the Sortino-ranked long/short spread?

## Cadence definition

Evaluate these intrablock reset intervals in calendar daily observations: **0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 days**.

- 0 means no intrablock weight reset; fixed contract quantities remain until scheduled holding-period expiry.
- 1 means daily target-weight reset.
- N > 1 means reset after each N complete open-to-open return intervals from the block entry open.
- No reset occurs at the scheduled holding-period expiry open because the strategy closes/reselects the pair there.
- A cadence greater than or equal to a configuration's holding period produces no intrablock reset for that configuration and must reproduce the fixed-quantity baseline.

## Frozen comparison contract

- Preserve the exact pinned source archive, 1,180-contract universe, OHLC data, UTC timing, signal formation, long/short selection, lookback range 1–366, holding range 1–366 and initial inverse-volatility weights from the existing experiments.
- At each scheduled block boundary, select one distinct long (highest trailing raw long-direction Sortino) and one short (lowest trailing raw long-direction Sortino), then enter at the next UTC daily open.
- Keep the selected pair and its original inverse-volatility target weights fixed throughout the block. Do not refresh signals or select replacement contracts between scheduled holding-period expiries.
- Between target resets, allow both legs' quote notionals and portfolio weights to drift naturally with their own price moves. Daily P&L must use the actual weights carried into that open-to-open interval, not reset target weights on every day.
- At a reset event, restore both legs to their original block target weights of then-current NAV, for 1.0x total gross exposure.
- Calculate turnover as the sum of absolute changes in long and short gross quote notionals divided by post-return NAV. Linear contract notional scales with price. Inverse contract quote notional remains fixed at face value; do not mark it as though it were a linear contract.
- No fees, funding or execution cost is inferred. Report turnover explicitly, without presenting it as net performance.
- Missing selected entry prices leave the block in cash. Missing held prices stop the path without interpolation or substitute contracts. Non-positive NAV is recorded as NAV_EXHAUSTED.
- Apply the same 365-observation / three-valid-block evidence floor to eligible rankings; exclude NAV_EXHAUSTED paths from the eligible leaderboard.
- Compare each cadence against both fixed-quantity and daily-rebalanced baselines on identical parameter pairs. Publish the entire grid for every newly computed cadence.

## Reuse and preservation

Cadence 0 reuses the already committed fixed-quantity 133,956-row full grid. Cadence 1 reuses the already committed daily-rebalanced 133,956-row full grid. Verify both SHA-256 hashes and row cardinalities before reuse. Only cadence 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 are recomputed. Do not modify either prior experiment, its QA, its source archive, or the permanent chronological OOS ledger.

## Required invariants

1. Cadence 0 and every cadence N >= H produce the same daily path as the fixed-quantity baseline for that parameter pair, up to numeric tolerance.
2. Cadence 1 reproduces the existing daily-rebalanced variant's daily path, rebalance count and aggregate turnover.
3. A cadence-N path carries drifted long/short weights between reset events and restores target weights only at the declared cadence.
4. Inverse contracts retain fixed quote face notional in both exposure drift and turnover accounting.
5. The accelerated kernel matches an independently written scalar implementation on deterministic and randomized synthetic paths.
6. Each newly generated cadence contains exactly 133,956 unique lookback/holding pairs; the baseline and daily-rebalance inputs must each pass the same complete-pair check.
7. Every published artifact is hashed in QA and the new experiment is committed without altering the prior experiments.

## Interpretation limits

Every cadence's best lookback/holding configuration is selected on the same historical sample; comparing independently optimized winners adds further multiple-testing bias. The fixed matched-parameter panel is necessary for interpreting cadence effects, but it does not create independent evidence. These are exploratory historical sensitivities, not a holdout, nested walk-forward test or executable-strategy result. Funding, fees, spread, slippage, market impact, borrow/financing, collateral conversion, actual exchange margin tiers and liquidation mechanics are excluded.
