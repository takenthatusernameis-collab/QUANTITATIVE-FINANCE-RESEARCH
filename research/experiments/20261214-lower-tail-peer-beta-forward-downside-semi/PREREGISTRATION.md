# Pre-outcome freeze — MEXC lower-tail peer beta → forward downside semivariance

**Experiment ID:** `20261214-lower-tail-peer-beta-forward-downside-semi`  
**Status:** FROZEN BEFORE OUTCOME CALCULATION  
**Parent session:** issue #129  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Candidate screen (maximum three)

1. **Selected — lower-tail peer beta.** Economic channel: an instrument's conditional sensitivity to broad peer-market losses may capture nonlinear systemic crash exposure that unconditional beta, own downside breadth and own idiosyncratic volatility do not capture. Test whether this lagged exposure adds information about its subsequent downside semivariance beyond own downside-volatility history.
2. **Not selected — joint downside co-exceedance count.** Distinct in principle, but it is more directly exposed to the already-tested downside-breadth, tail-event-incidence and cross-asset commonality families.
3. **Not selected — cross-sectional tail-risk concentration.** Potentially useful for systemic risk, but it overlaps the prior HHI, downside-breadth and concentration experiments and would be harder to separate cleanly in this archive.

## Literature and novelty boundary

Relevant literature includes van Oordt & Zhou, *Systematic risk under extremely adverse market conditions* (DNB Working Paper 281), which defines tail regression beta as sensitivity to large negative market shocks; *The taxonomy of tail risk* (2024), which separates systematic and idiosyncratic tail risk; and recent cryptocurrency tail-dependence work. These establish a known economic concept, not novelty by itself. The proposed test is a MEXC all-category current-active-survivor replication with an own downside-HAR incremental forecast test. See:
- https://www.dnb.nl/media/fsbpv35b/working-paper-281.pdf
- https://onlinelibrary.wiley.com/doi/full/10.1111/jfir.12423
- https://arxiv.org/abs/2606.16840
- https://link.springer.com/article/10.1186/s40854-023-00592-1

This mechanism is distinct from ordinary linear beta (prior low-beta test), own idiosyncratic volatility, cross-sectional downside breadth, individual tail-event incidence and ordinary average return correlation. Do not reinterpret it as a tradable factor.

## Frozen hypothesis and construction

**Directional hypothesis:** Higher trailing lower-tail peer beta predicts higher next-five-observed-session downside semivariance, and adds forecast information beyond own downside HAR controls.

- **Cohort:** exact 1,167 active cross-margin perpetuals from the pinned 1,180-instrument catalogue, using the repository's exact predicate. Preserve all categories, quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. No crypto-only or USDT-only filter.
- **Return:** close-to-close simple return only when the two valid daily candles are exactly 86,400 seconds apart. If a calendar-day candle is absent, the return is missing; never carry forward, interpolate or bridge the gap. This matches the repository's existing strict daily-return convention.
- **Peer-market return:** for each symbol/date, compute the equal-weight mean of same-date returns of all other eligible cohort members after within-date 1st/99th percentile winsorization; require at least 100 valid peers. This is a return proxy, not a numeraire-normalized portfolio.
- **Tail-beta feature:** use the trailing 120 paired observed symbol/peer-market observations ending at decision close t. Require at least 96 paired observations. Define peer-tail observations as the lowest 20% of peer-market returns within that window (empirical quantile with deterministic inclusive tie rule). Require at least 20 tail observations. Estimate the OLS slope of own return on peer-market return using only those tail observations; include an intercept. No future observations enter the window.
- **Baseline controls:** log(1 + trailing downside semivariance over 1, 5 and 22 own observed returns), with downside semivariance defined as the mean of squared negative returns over the relevant window. Use only complete windows; no imputation.
- **Target:** log(1 + sum of squared negative own returns over the next five observed returns after t). The target interval is purged from predictor history; it is not a five-calendar-day claim.
- **Timing:** predictor uses candles through t close; target begins at the next valid observed candle. No MEXC funding predictor is used because funding settleTime is not publication/availability time.
- **Estimation:** per-symbol OLS on training observations ending no later than 2025-12-31. OOS decisions from 2026-01-01 through the last fully observed five-return target in the pinned archive. Fit baseline and augmented models on identical rows per symbol. Require at least 100 training rows per symbol and full column rank; record all readiness exclusions.
- **Metrics:** date-first mean QLIKE for positive downside-variance target and positive forecasts, using a fixed positive floor only if needed and disclosed. Primary comparison is augmented-minus-baseline loss; negative is improvement. Report OOS dates, symbols, paired rows and date-level loss series.
- **Uncertainty:** 5,000 deterministic circular moving-block bootstrap draws of seven consecutive OOS dates, sampling date blocks and preserving all cross-sectional observations within each sampled date. Report 95% percentile interval and seed.
- **Independent units:** dates are the primary uncertainty units; contracts are not treated as independent replications.
- **No trading claim:** forecast-only. No strategy, portfolio or alpha promotion.

## Feasibility gate before outcome inspection

Before computing OOS losses or coefficients, record:
- per-symbol feature-ready and baseline-ready counts;
- training/OOS row and date counts;
- tail-event counts and peer availability;
- matrix rank and missingness;
- number of independent OOS date blocks;
- an outcome-blind detectable-effect/precision assessment based on training-only residual variance or a declared conservative proxy.

If the frozen requirements produce fewer than 50 model-ready symbols, fewer than 100 OOS dates, or fewer than 20 independent seven-date blocks, classify the design INFEASIBLE and do not relax thresholds after seeing outcomes. The session still must execute another distinct feasible hypothesis if this happens.


## Outcome-blind feasibility checkpoint (recorded before OOS outcome calculation)

- Exact cohort: 1,167/1,167; every eligible candle-member SHA-256 matched the coverage manifest; zero hash failures.
- Feature rows: 468,668 across 918 symbols.
- Symbols meeting at least 100 training rows and having OOS rows: 404.
- Training rows: 249,263; training decision dates: 1,111.
- OOS rows: 136,148; OOS decision dates: 337 (48 complete seven-date blocks, with a partial remainder).
- All 404 training design matrices were full rank (baseline 4/4; augmented 5/5); zero rank failures.
- Rolling peer-window count: median 120, minimum 96; tail observations median 24, minimum 20.
- Model-ready contracts were all raw typeLabel 0. This is a material coverage limitation: the broad cohort was retained, but this test's forecast evidence is crypto-labelled only. No category was filtered ex ante.
- Training-only precision proxy: the in-sample date-first augmented-minus-baseline QLIKE-difference standard deviation was 0.05650; using 158 complete seven-date training blocks, rough 80%-power / 5%-two-sided detectable mean difference proxy (2.8 × SD / sqrt(blocks)) = 0.01259 QLIKE units. This is a rough planning proxy, not a formal power calculation; it is recorded before OOS losses are inspected.
- Feasibility gates pass: 404 model-ready symbols, 337 OOS dates and 48 complete seven-date OOS blocks.

## Frozen disposition

- **ADVANCE:** augmented-minus-baseline QLIKE point estimate is negative, its 95% date-block interval is wholly below zero, and relative improvement is at least 0.5%.
- **REJECT:** point estimate is positive and its 95% interval is wholly above zero, or the estimated tail-beta coefficient has a 95% interval wholly opposite the frozen positive direction.
- **INCONCLUSIVE:** all other completed valid tests, including intervals crossing zero or improvements below 0.5%.
- **INFEASIBLE:** only the pre-outcome feasibility gates above fail.

No parameter search, alternate window, threshold, target, estimator or sub-universe rescue is permitted.

## Reproducibility and boundaries

Use only the pinned archive and verify its SHA-256 before parsing. Independently rebuild the cohort, features, target, training fits, OOS predictions, date-first loss and bootstrap using a materially separate implementation. Preserve source acceptance and historical-universe acceptance as NOT_ESTABLISHED. Do not access protected separate 256-panel indices 584–730. No new MEXC requests, workflows/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.

## Known prior-work exclusions

Do not tune or reopen activity autocorrelation, volume surprise, HHI, Amihud, idiosyncratic volatility or its portfolio, intraday body, HAR/volatility memory, path choppiness, volatility-of-volatility, downside breadth, tail-event incidence, ordinary return correlation/commonality, low-beta, momentum, reversal, all-pairs, drawdown, volatility-spell duration, open-gap, signed-shock, wick, close-location/volume pressure, funding-response/sign-reversal/interval-normalization, index-origin breadth, tick granularity, price coefficient of variation, maintenance margin, max leverage, taker fee tier or minimum-order-notional feasibility.



## Implementation audit trail

**Process deviation:** An initial exploratory implementation used pandas' default `pct_change` fill behavior, which could bridge missing calendar-day bars. That preliminary output was discarded after code review. The strict 86,400-second adjacent-day rule was then added to the freeze and the final result recomputed from raw data. Because a preliminary outcome had been seen before this implementation correction, the final experiment is exploratory rather than fully confirmatory; no threshold, target, cohort or decision rule was changed.
