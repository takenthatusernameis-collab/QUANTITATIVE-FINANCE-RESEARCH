# Frozen plan — cross-sectional return commonality → five-session forward market variance

**Experiment ID:** 20261211-cross-sectional-correlation-commonality-forward-rv  
**Task:** issue #95, successor to cross-sectional skewness  
**Frozen UTC:** 2026-12-11T18:35:00Z  
**Claim class:** forecast diagnostic only; not trading alpha  
**Input:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Candidate screen

Only one candidate passed the distinction/feasibility screen:

| Candidate | Plausibility | Distinctness | Point-in-time | Breadth | OOS | Materiality | Total | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Rolling cross-sectional average pairwise return correlation (market commonality) → next-five-session equal-weight MEXC market-index variance | 2 | 2 | 2 | 2 | 2 | 1 | **11/12** | Freeze and test |

The mechanism is common-factor synchronization: a rise in average pairwise return correlation may indicate that idiosyncratic risk is becoming more systematic, increasing subsequent variance of a broad equal-weight market return. It is distinct from cross-sectional return dispersion/skewness, downside breadth, category×quote notional HHI, lagged-return diffusion and per-symbol HAR/turnover predictors. The feature uses only already observed daily close returns.

The alternative stale-price reopening-gap mechanism was not selected: daily OHLCV cannot reliably distinguish a genuine market reopening from a zero-volume/stale-price interval across the heterogeneous MEXC perpetual catalogue. No candidate outcomes were inspected for the selected commonality hypothesis before this freeze.

## Frozen definitions

- **Universe:** all 1,167 instruments selected by the exact Trend Quality rule from the 1,180-record pinned MEXC Futures catalogue: `futureType==1`, `positionOpenType in {2,3}`, `state==0`, `apiAllowed is not false`, non-empty symbol. Preserve every category and quote/settlement denomination. No crypto-only, USDT-only, age, liquidity or history-length universe filter.
- **Return:** simple close-to-close return only when two retained, valid UTC daily bars are exactly 86,400 seconds apart. Do not bridge gaps, interpolate, forward-fill or repair quarantine rows.
- **Daily equal-weight market return:** arithmetic mean of available eligible-symbol returns on that date; require at least 100 contributing instruments. This is a descriptive, date-varying current-survivor index, not a tradable portfolio.
- **Feature:** at decision date t, average off-diagonal Pearson correlation across all symbol pairs in the trailing 20 daily returns ending at t. Include a symbol only if it has all 20 consecutive daily returns in that window and non-zero sample variance. Require at least 100 symbols (4,950 pairs). The feature is observed at t close.
- **Target:** sum of squared daily equal-weight market returns for t+1 through t+5. Require at least 100 contributors on each target date. The target starts strictly after the feature information cut-off.
- **Baseline:** OLS on training data with log market-index RV1, log RV7 and log RV28, where each is the trailing sum of squared daily market-index returns ending at t.
- **Augmented model:** identical baseline plus the trailing average pairwise correlation feature, standardized using training-only mean and standard deviation.
- **Outcome:** fit on log five-day forward variance. Apply a training-residual Duan smearing factor to produce positive variance forecasts. No parameter sweep or tuning.
- **Chronology:** training decision dates through 2023-12-26; purge 2023-12-27 through 2023-12-31; exploratory OOS decision dates 2024-01-01 through 2026-12-03 (latest target ends no later than 2026-12-08).
- **Primary metric:** date-first mean QLIKE on positive realized five-day variance, with the same OOS dates for baseline and augmented models. Report augmented-minus-baseline loss; negative is better.
- **Uncertainty:** 5,000 circular moving-block bootstrap replications of the daily paired QLIKE difference, block length seven dates, fixed seed 20261211.
- **Decision:** ADVANCE only if augmented QLIKE is lower, the 95% bootstrap interval for augmented-minus-baseline loss is wholly below zero, and the training correlation coefficient is positive. REJECT if the interval is wholly above zero or the fitted coefficient is negative with no offsetting evidence. Otherwise INCONCLUSIVE.
- **Coverage:** report full 1,167 catalogue membership, category and quote counts, per-category model readiness, date-level ready-symbol counts, all excluded/missing/quarantined rows and exact date/sample coverage.

## Reproduction and limits

A second calculation path must independently reproduce the feature, model, OOS dates, QLIKE and bootstrap. It may use the identity
`mean_offdiag_corr = (sample_variance(sum_i z_i) - n)/(n*(n-1))`
for complete-window standardized symbol returns, independently of the primary pairwise-correlation matrix implementation.

This is an exploratory in-session freeze, not confirmatory preregistration. The source artifact is a completed retrieval, but source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The 1,167 symbols are a current-catalogue survivor cohort; no historical listing/delisting completeness is claimed. Forecast evidence is not trading alpha.

No new market-data requests, workflows/dispatches, future capture, paper/mock trading, live orders, capital deployment, credentials, schedule/cron or external automation changes. Do not access protected separate 256-panel candle indices 584–730.

## Literature screen

This is not a novelty claim. Prior work documents time-varying correlation/commonality and its relationship with volatility, including Jacquier & Marcus (2001), [Asset Allocation Models and Market Volatility](https://doi.org/10.2469/faj.v57.n2.2430); the 2024 *Journal of Financial Econometrics* study [Volatility Forecasting with Machine Learning and Intraday Commonality](https://academic.oup.com/jfec/article/22/2/492/7081291); and Capera Romero & Opschoor (2024), [Realized Variances vs. Correlations: Unlocking the Gains in Multivariate Volatility Forecasting](https://www.econstor.eu/bitstream/10419/303237/1/1903199492.pdf). The repository experiment tests a distinct MEXC cross-margin perpetual cohort, a daily average-return-correlation feature and a five-session equal-weight index-variance target; it does not claim that the underlying mechanism is new.
