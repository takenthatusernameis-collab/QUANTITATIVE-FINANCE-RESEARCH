# Fresh candidate-discovery decision after peer-volatility forecast — 2026-12-09

**Disposition:** one bounded OHLC range-information forecasting replication selected; no outcomes calculated and no strategy admitted.
**Scope:** pinned offline MEXC panel only; fixed 256-contract current-catalogue survivor cohort.

## Reconciliation

The current README supersedes stale handoffs. The 50-day momentum corrected-publication task is already completed and rejected. The leave-one-out peer-volatility forecast is also complete and was not advanced because its QLIKE gain was concentrated (TAIKO_USDT contributed 61.4% of positive per-asset contributions), log-RMSE worsened, and pooled OOS R² versus the development-mean benchmark was negative. Do not reopen either result or the earlier momentum, reversal, MAX, low-volatility, all-pairs, same-weekday, downside-shock, volatility-compression, breadth, salience or Amihud work.

## Protected data boundary

Use only the already pinned offline MEXC data:
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`

The panel has 731 daily bars. Fixed cohort: 256 current-catalogue MEXC USDT perpetual survivors. Source and historical-universe acceptance remain `NOT_ESTABLISHED`. Do not access indices 584–730 in any form. No network data requests, alternate venue, new workflow, future capture, paper/mock trading, live orders, capital deployment or external automation changes.

## Comparative shortlist (maximum three)

### 1. OHLC range-based variance information — SELECT
Mechanism: intraday high/low/open/close geometry within each daily bar may contain information about subsequent daily close-to-close variance that is not captured by an own-history close-to-close HAR-style baseline. This is a measurement/predictive-information question, not a claim about intraday realized variance, causal price discovery or executable alpha.

Closest foundational literature:
- Parkinson (1980), *The Extreme Value Method for Estimating the Variance of the Rate of Return*, Journal of Business 53(1), 61–65. DOI: https://doi.org/10.1086/296071
- Garman & Klass (1980), *On the Estimation of Security Price Volatilities from Historical Data*, Journal of Business 53(1), 67–78. DOI: https://doi.org/10.1086/296072
- Rogers & Satchell (1991), *Estimating Variance from High, Low and Closing Prices*, Annals of Applied Probability 1(4), 504–512. DOI: https://doi.org/10.1214/aoap/1177005835

Feasibility: the pinned daily OHLC panel contains open, high, low and close, so a fixed range estimator can be calculated without external data. The question is distinct from cross-sectional low-volatility ranking and leave-one-out peer-volatility forecasting: it tests whether within-bar range information adds forecast information for the same asset's future variance. Use one preselected estimator (Garman–Klass) and one fixed comparison, not a contest among estimators.

Limitations: daily bars do not provide intraday realized variance; 00:00 UTC bar boundaries are arbitrary; jumps, 24/7 trading and market microstructure can affect range estimators; daily OHLC may have vendor/exchange construction limitations. Results are exploratory on a survivor cohort with prior repository exposure.

### 2. Cross-sectional return-skewness / tail-shape forecasting
Potential mechanism: cross-sectional asymmetry of recent returns may signal subsequent market-wide dispersion. Not selected because it is close to prior downside-shock, breadth, dispersion and volatility-spillover work; many window/threshold choices would create avoidable researcher degrees of freedom.

### 3. Volume-confirmed price impact / liquidity state
Potential mechanism: volume-normalized price movement may forecast subsequent variance or reversals. Not selected because the repository already contains an Amihud/liquidity investigation, and daily candle volume is not order-book depth, spread, executable capacity or reliable historical market impact. Re-entry requires a materially different identification question and an explicit prior-result comparison.

## Decision

Select candidate 1 only as a bounded literature replication of incremental forecast information. Do not admit a trading strategy. The institutional long/short preference is inapplicable to this univariate predictive diagnostic; no artificial short leg is warranted.

Prepared task: [MEXC OHLC range-information variance forecast](../tasks/MEXC-OHLC-RANGE-VARIANCE-FORECAST-2026-12-09.md).

No outcome calculation was performed in discovery. No source acceptance or historical-universe acceptance is implied.
