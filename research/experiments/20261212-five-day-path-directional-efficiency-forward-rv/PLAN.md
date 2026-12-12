# Pre-outcome freeze — five-session path directional efficiency → forward total RV

**Frozen:** 2026-12-12 13:19:30 UTC, before calculating the test outcomes.  
**Input:** MEXC run 48133793141 / artifact 16212166674; SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Candidate screen (0–2 each)

| Candidate | Plausibility | Distinctness | Point-in-time | Breadth | OOS feasibility | Materiality | Total | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Five-session path directional efficiency (choppiness) → forward total RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Select |
| OHLC range-estimator increment → forward RV | 2 | 0 | 2 | 2 | 2 | 1 | 9 | Reject: overlaps the prior OHLC range-estimator screen |
| Cross-sectional volatility concentration → aggregate forward RV | 2 | 0 | 2 | 1 | 2 | 1 | 8 | Reject: overlaps HHI/commonality/tail-breadth family |

## Mechanism and hypothesis

A path with substantial cumulative absolute movement but little net displacement reflects repeated two-sided reversals rather than persistent directional movement. Such path inefficiency may proxy unresolved price discovery / transient disagreement and could add information about subsequent volatility not captured by the level of recent realized variance.

For symbol i at decision date t, use five consecutive prior daily close-to-close log returns r:

`chop_t = 1 - abs(sum(r[t-4:t])) / sum(abs(r[t-4:t]))`.

Set chop to zero when the denominator is zero. It is bounded [0,1]. Larger values indicate less directional efficiency. The directional hypothesis is a positive coefficient: greater choppiness predicts greater subsequent total variance. This is a simple OHLCV-derived daily path proxy, not a measure of actual order flow or intraday path signatures.

## Frozen target and models

Target: sum of squared close-to-close log returns on t+1 through t+5, requiring five consecutive valid future UTC daily returns.

Baseline, fitted separately per symbol:
`log(RV5_fwd) = intercept + b1 log(RV1) + b5 log(RV5) + b22 log(RV22) + error`.

Augmented model adds only `chop_t`. RV windows are sums of prior consecutive daily squared log returns ending at t. Both models use identical rows, OLS, training-only residual exponential smearing, and strictly positive finite forecasts. No tuning or alternative horizons.

## Sample, universe and data integrity

- Exact active cross-margin perpetual predicate on raw MEXC catalogue: `futureType==1`, `positionOpenType in {2,3}`, `state==0`, `apiAllowed is not false`, nonempty unique symbol. Expected 1,167 of 1,180.
- Keep all categories, quote and settlement denominations. Membership and model readiness remain separate.
- Only valid unquarantined daily bars from the exact-hash-verified archive. No interpolation or gap bridging; every return interval must be exactly 86,400 seconds.
- Require 100 complete training observations and 20 OOS observations per symbol; full rank for both models.
- Training decision dates 2021-01-21 through 2023-12-26 inclusive; five-return targets end no later than 2023-12-31.
- OOS decision dates 2024-01-01 through 2026-12-03 inclusive.
- Do not access protected separate 256-panel indices 584–730.

## Metric and decision

Primary metric is QLIKE `y/f - log(y/f) - 1`. Average within symbol-date, then equally across symbols within UTC date, then equally across dates. Bootstrap the date-level loss difference with 5,000 circular seven-date blocks, seed 20261212.

ADVANCE only if augmented-minus-baseline mean QLIKE is negative and its 95% interval wholly below zero. REJECT only if mean is positive and interval wholly above zero. Otherwise INCONCLUSIVE. Forecast diagnostic only, never alpha or causal evidence.

## Literature checked before outcomes

- Mansor, Green & Metcalfe (2018), “Directionality and volatility in high-frequency time series,” reports directionality can lead volatility increases in some settings and is weakly associated with volatility; it motivates testing a path-directionality feature but does not validate this specific efficiency ratio or MEXC effect: https://doi.org/10.1002/hf2.10008
- Lyu & Lee (2026), “Scale or speed? When do path signatures improve volatility-regime forecasts?”, studies path information in volatility forecasts and reports HAR remains difficult to beat: https://arxiv.org/abs/2610.06690
- Poon & Granger (2003), “Forecasting Volatility in Financial Markets: A Review,” reviews forecast evaluation and volatility measurement: https://doi.org/10.1257/002205103765762743

## Frozen exclusions

Do not tune/reopen any prior listed hypothesis, including sign-pattern entropy, signed-return asymmetry, signed-shock downside semivariance, HAR-RV memory, volatility spell, open-gap, drawdown, tail incidence, skewness, commonality, turnover/volume, close-location pressure, cross-sectional dispersion, funding, momentum, reversal, pairs, Daily MAX or calendar/weekend effects. This is a distinct path-geometry proxy, not a cosmetic parameter change to those tests.
