# Pre-outcome freeze — asymmetric return shock and forward total realized variance

**Frozen at:** 2026-12-12T11:45:00Z (before outcome calculation)  
**Base main SHA:** c93ce5d7ba9ea74feb71f304fd118f2aa3a1579d  
**Disposition:** pending empirical test; this file is the pre-outcome specification.

## Candidate screen (0–2 each; total /12)

| Candidate | Mechanism | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A | Asymmetric return–future total-variance response (leverage / inverse-leverage) | 2 | 2 | 2 | 2 | 2 | 1 | 11 | Select |
| B | Dollar-turnover × absolute-return interaction → forward variance | 2 | 0 | 2 | 2 | 2 | 1 | 9 | Reject: overlaps turnover-surprise / volume-pressure work |
| C | Intraday high-low range share → next-session tail variance | 2 | 0 | 2 | 2 | 2 | 1 | 9 | Reject: overlaps OHLC range-estimator and tail-incidence studies |

The selected question is a distinct target/estimand from the prior signed-shock → downside-semivariance experiment: this test predicts **total** five-session realized variance, conditional on a HAR-RV benchmark, and does not model downside semivariance. Do not reinterpret it as a re-run of the prior target.

## Hypothesis and mechanism

A daily return shock may have an asymmetric relationship with subsequent total variance: equal-magnitude negative and positive shocks may carry different information about future risk. Traditional leverage-effect intuition predicts negative shocks increase subsequent volatility, while crypto literature reports both conventional and inverse asymmetry across assets and scales. Therefore the empirical alternative is two-sided; no directional result is assumed.

## Frozen sample and data

- Use only the already-retained MEXC Futures archive: run 48133793141, artifact 16212166674.
- Required archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Verify SHA-256 before extraction or parsing.
- Build membership from raw `contract_detail.json` using exactly `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and nonempty symbol. Expected 1,167 of 1,180 observed perpetuals; reconcile exact symbol set and all categories/quotes. This is a current-catalogue survivor cohort, not a historically complete universe.
- Use only valid, unquarantined daily OHLCV rows. No interpolation, calendar filling, or bridging missing daily bars. Do not access protected separate 256-panel indices 584–730.
- Candle timestamps are UTC daily open timestamps. A return is valid only between consecutive UTC daily bars exactly 86,400 seconds apart.

## Frozen predictor, target and model

For symbol i and UTC daily bar t, define close-to-close return (r_{i,t}=C_{i,t}/C_{i,t-1}-1). Define daily variance proxy (v_{i,t}=r_{i,t}^2).

The target is the **five-session forward total realized variance**:
[
RV5^{fwd}_{i,t}=sum_{k=1}^{5}r_{i,t+k}^{2},
]
requiring five consecutive valid future daily returns with no missing calendar bars.

Baseline per-symbol model:
[
log(RV5^{fwd}_{i,t})=a_i+b_{1i}log(RV1_{i,t})+b_{5i}log(RV5_{i,t})+b_{22i}log(RV22_{i,t})+epsilon_{i,t}.
]
Here RV1, RV5 and RV22 are sums of the previous 1, 5 and 22 consecutive daily squared returns ending at t; all features are strictly known at t.

Augmented model adds the signed return (r_{i,t}) as one linear term. Its coefficient is unrestricted. A negative coefficient is conventional leverage asymmetry; a positive coefficient is inverse asymmetry. The primary question is whether signed return adds OOS information beyond return magnitude and HAR-RV state. No other interactions, thresholds, transformations or alternative horizons are permitted.

Use a 1e-14 positive floor only for logarithms. Fit OLS separately by symbol. Estimate smearing factors from training residuals only and apply identically to baseline and augmented forecasts. Forecasts must be finite and strictly positive.

## Chronology and eligibility

- Development/training decision dates: 2021-01-21 through 2023-12-26.
- Purge: exclude training observations whose five-session forward target extends beyond 2023-12-31.
- OOS decision dates: 2024-01-01 through 2026-12-03.
- Each symbol requires at least 100 complete training observations and 20 OOS observations. Keep the 1,167 catalogue members in the universe ledger; report model-specific readiness separately.
- Baseline and augmented models must use identical rows per symbol.
- No fit, transformation or smearing estimate may use OOS outcomes.

## Primary metric and uncertainty

Compute squared-error-free QLIKE for positive variance target y and forecast f as (y/f-log(y/f)-1). First average observations within symbol-date (one row per symbol-date), then average equally across symbols within each UTC date, then equally across dates. Report baseline, augmented and augmented-minus-baseline OOS QLIKE; lower is better.

Use 5,000 circular moving-block bootstrap replications of the date-level loss-difference series, block length 7 dates, deterministic seed 20261212. Report the two-sided 95% percentile interval. Also report the median per-symbol signed-return coefficient and its sign distribution, but do not use coefficient p-values as the primary decision criterion.

## Frozen decision rule

- ADVANCE only if augmented-minus-baseline QLIKE is negative and the entire 95% interval is below zero, with no numerical/rank/data-integrity failure.
- REJECT if augmented-minus-baseline QLIKE is positive and the entire interval is above zero.
- Otherwise INCONCLUSIVE.
- A data-access/hash/coverage failure is a data-access block, not an economic result.
- This is a forecast diagnostic only, never trading alpha or causal proof.

## Literature context checked before outcomes

- Alagidede et al. (2020), “Modelling Asymmetry and Leverage in Cryptocurrencies and Emerging Financial Markets,” reports diffuse asymmetry and evidence of inverse leverage behaviour for some major crypto assets. DOI: https://doi.org/10.1111/1759-3441.12308
- Kakinaka & Umeno (2022), “Asymmetric volatility dynamics in cryptocurrency markets on multi-time scales,” finds scale- and asset-dependent conventional/inverse asymmetry. DOI: https://doi.org/10.1016/j.ribaf.2022.101754
- Huang, Ni & Xu, “Leverage effect in cryptocurrency markets,” reports diffusive and jump components can have opposite signs: https://pure.psu.edu/en/publications/leverage-effect-in-cryptocurrency-markets/
- The literature motivates a two-sided asymmetry test; it does not establish a MEXC result.

## Explicit exclusions

Do not tune or reopen the prior signed-shock → downside-semivariance test, volatility-spell duration, open-gap shock, drawdown depth, HAR-RV memory, volatility-of-volatility, tail incidence, skewness, commonality, sign-pattern entropy, listing-age decay, turnover surprise, volume pressure, close-location pressure, cross-sectional dispersion, funding response, momentum, reversal, pairs, or weekend/calendar effects.

No new market-data requests, workflows/dispatches, future capture, external automation/schedule changes, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, or access-control workarounds. Keep source and historical-universe acceptance NOT_ESTABLISHED.
