# Task closure — MEXC Sortino inverse-volatility spread matrix

**Completion:** `TEST_COMPLETED_INCONCLUSIVE`  
**Research disposition:** do not advance as validated trading alpha  
**Completed:** 2026-12-18  
**Experiment:** `20261218-sortino-spread-matrix`

## Corrected implementation and verification

- Evaluated all 133,956 lookback/holding combinations (366 × 366).
- Initial total gross exposure is 1.0× starting NAV, allocated asymmetrically by inverse volatility; the lower-volatility leg receives the larger share.
- Contract quantities remain fixed until scheduled holding-period expiry. Gross exposure, net exposure and gross/current-NAV leverage may drift freely; there is no exposure-triggered rebalance or early exit.
- A non-positive NAV is separately recorded as `NAV_EXHAUSTED`; missing held prices censor the path without interpolation or replacement.
- Independent scalar reproduction and deterministic validation are required before the result is considered complete.

## Recomputed best evidence-eligible configuration

- Lookback / holding: **314 / 100 days**.
- Annualized Sortino: **2232.96**; cumulative return: **-24.8219%**; annualized volatility: **364717.6701%**; max drawdown: **-99.9968%**.
- Measured daily observations: **1,800**; calendar coverage: **100.00%**.
- Selected blocks: **18**; observed position-days: **1800**; exposure-triggered early exits: **0**.
- Maximum observed gross exposure/current NAV across selected blocks: **50,722.1×**.
- Minimum observed equity: **0.00359%** of starting equity (2024-12-09); maximum one-day return: **+809,928.348%** (2024-12-10).
- The exceptionally high Sortino is driven by an almost total NAV collapse followed by an extreme rebound. It is a mechanically computed in-sample rank, not a credible standalone risk-adjusted performance result.

## Why the result remains inconclusive

1. The winner is selected from 133,956 configurations on the same full sample; there is no pristine holdout, walk-forward validation, PBO, or Deflated Sharpe adjustment.
2. The 1,180-contract input is one observed catalogue snapshot; historical listing/delisting completeness and independent exhaustiveness are not established.
3. Funding, fees, spread, slippage, market impact, borrow/financing, and actual collateral/margin/liquidation mechanics are not modeled.
4. Initial 1.0× gross sizing is followed by fixed-quantity drift. Observed leverage relative to current NAV can exceed 1.0×; the study does not claim that MEXC margin could sustain every such path.
5. Multiple-testing and data reuse mean the best in-sample Sortino is exploratory evidence, not proof of persistent alpha.

No live trading, paper trading, scheduled automation, or exchange write action was performed.
