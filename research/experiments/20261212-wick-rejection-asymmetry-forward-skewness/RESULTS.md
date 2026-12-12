# Results — wick-rejection asymmetry → five-session forward realized-return skewness

**TEST_COMPLETED_REJECT — forecast diagnostic only; not trading alpha.**

## Sample and source verification

- Raw catalogue: 1,180 perpetual contracts.
- Exact active cross-margin cohort: 1,167 unique symbols.
- Model-ready: 160 symbols.
- Training observations: 105,863.
- OOS observations: 170,880 across 1,068 UTC dates.
- Full cohort and all category/quote/settlement denominations retained; readiness is model-specific.
- Pinned archive SHA-256 matched exactly; ZIP CRC passed.
- All 1,180 coverage rows reconciled.
- All 2,360 candle/funding gzip members checked against coverage SHA-256 and declared row counts; 620,033 candle rows and 1,812,557 funding rows reconciled.
- Six quarantined OHLCV rows were excluded at their exact timestamps. No bars were repaired or interpolated.

## Primary results

| Metric | Baseline | Baseline + wick imbalance |
|---|---:|---:|
| Date-first OOS MSE | 0.4279430275 | 0.4287798409 |

- Augmented-minus-baseline MSE: **+0.0008368134**.
- Relative deterioration: **+0.19554%**.
- 95% seven-date circular block-bootstrap interval: **[+0.0006169812, +0.0010653910]**.
- Median per-symbol wick coefficient: **+0.00847436**.
- Share of positive per-symbol coefficients: **60.625%**.

The entire uncertainty interval is above zero, so the frozen rule rejects this wick-imbalance addition to the trailing-skewness baseline on this sample.

## Interpretation

The feature did not improve prediction of five-session return skewness. This is not a rejection of all candlestick or wick information, only the specified normalized upper-minus-lower wick feature, target, horizon, cohort and model. The daily candle cannot identify actual intraday order flow, trader intent or liquidity absorption. A positive wick coefficient does not establish a causal or executable effect.

This was an exploratory in-session freeze; the design script existed before the outcome calculation, but the PLAN file was committed afterward. It is not confirmatory evidence. The 1,167 instruments are a current-catalogue survivor cohort, not a proven historical point-in-time universe. The source endpoint's completeness is not independently established.

No strategy portfolio, fees, funding, slippage, capacity or net return was tested. **No validated/promotable trading alpha is established.** Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
