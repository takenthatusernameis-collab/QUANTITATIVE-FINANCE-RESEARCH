# Preregistration — 60-return Sortino incremental cross-sectional predictive content

**Experiment ID:** `20261220-sortino-incremental-predictive-content`  
**Freeze:** 2026-12-20, before local outcome calculations in this experiment  
**Claim class:** forecast-only cross-sectional predictive diagnostic; not trading alpha  
**Data:** offline replay of immutable MEXC historical acquisition run `48133793141`, archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Hypothesis and novelty

A cross-sectional Sortino score measures downside-normalized historical return. The hypothesis is that, at a fixed 60-return formation window, it contains positive information about subsequent cross-sectional returns **beyond** ordinary compounded momentum and realized volatility. This is a factor-attribution / incremental-predictive-content question, not a change to the pre-existing lookback/holding-period grid, rebalance cadence, portfolio weighting or cash-overlay rules.

The main mechanism question is whether asymmetric downside normalization adds predictive content after controlling for the two obvious information components that can drive a Sortino ranking: trailing return and return dispersion. No portfolio is constructed and no existing strategy result is recomputed.

## Universe and source controls

Use all 1,180 perpetual instruments in the pinned MEXC catalogue snapshot. Preserve all returned categories and quote/settlement denominations. Do not apply a crypto-only, USDT-only, age, liquidity, or category filter. The universe is a current-catalogue survivor cohort, not a historically complete listing/delisting panel. Catalogue exhaustiveness, source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

Validate the archive SHA-256 and ZIP CRC. For every perpetual, require `candle_source_status=COMPLETED`, `candle_validation_status` in `{PASS, PARTIAL_ROW_QUARANTINE}`, matching candle member SHA-256 and matching row count. Validate daily timestamp alignment/order, uniqueness, positive finite OHLC and OHLC consistency. Never forward-fill, interpolate, or silently repair malformed data; malformed quarantined rows remain missing.

## Signal timing and features

- Daily UTC signal time: after the completed daily close at index `t`.
- Common warm-up: first signal date 2022-01-02 (index 366), matching the existing Sortino matrix's common warm-up convention.
- Formation window: exactly 60 consecutive observed close-to-close daily simple returns ending at `t`; every one of the 61 closes must be observed.
- Sortino feature: `mean(r) / sqrt(mean(min(r, 0)^2))`; annualization is omitted because it does not affect same-date ranks. If downside RMS is zero and mean is positive, score is `+infinity`; if all returns are zero, score is zero.
- Momentum control: compounded return over the same 60 returns, `product(1+r)-1`.
- Volatility control: sample standard deviation (`ddof=1`) of those 60 returns. Rank-transform `log(max(volatility, 1e-12))`, so zero-volatility observations remain explicit ties at the floor rather than being dropped.
- Minimum cross-section: 50 instruments with all three signal features and a valid horizon-specific outcome endpoint.

## Outcomes and horizon

Fixed calendar-day forward horizons: 1, 5 and 20 days. Outcome is `close[t+h]/close[t]-1`; the close at `t` and the close at `t+h` must both exist and be positive. Intervening daily rows are not required for this point-to-point label, which allows valid non-24/7 instruments to remain represented; no price is filled or interpolated. The horizon is calendar days, not asset-specific trading sessions. Each date/horizon uses its own pairwise-complete cross-section.

## Primary endpoint and secondary diagnostics

**Sole primary endpoint:** mean OOS date-level five-calendar-day partial Spearman IC between 60-return Sortino ranks and forward-return ranks, conditional on same-date 60-day momentum ranks and log-volatility ranks.

For each date, convert Sortino, momentum, log-volatility and forward returns into average ranks (ties receive average ranks). Fit separate OLS projections of Sortino rank and forward-return rank on an intercept, momentum rank and log-volatility rank. The partial Spearman IC is the Pearson correlation of the two residual series. Require full-rank control design.

Secondary diagnostics, descriptive unless otherwise stated:
- Standalone Spearman IC for Sortino, momentum and volatility at each horizon.
- Sortino top-minus-bottom decile forward-return spread, with deterministic stable symbol tie-breaks.
- Partial Sortino IC and decile spreads for 1- and 20-day horizons.
- The 2022–2024 training split for comparison with the frozen OOS screening split.

## Chronological split and inference

- Training signal dates: 2022-01-02 through 2024-12-31.
- OOS screening signal dates: 2025-01-01 through 2026-11-18 (last signal date that has a 20-calendar-day endpoint inside the pinned data window).
- The OOS period is screening-only, not a pristine untouched holdout, because the same data/period has appeared in prior research. State this prominently.
- Inference: 2,000-replicate circular moving-block bootstrap over chronological date-level IC/spread series, 40-calendar-day blocks, fixed seed `20261220`; report percentile 95% CIs and a two-sided centered bootstrap mean-test p-value.
- Effective inference unit is the date-level cross-sectional statistic. Block resampling handles temporal dependence and overlapping labels, but not all cross-instrument dependence.

## Frozen decision rule

Exploratory forecast-only advance requires **both**:
1. mean OOS five-day partial Sortino IC > 0 and its 95% block-bootstrap CI lower bound > 0; and
2. mean OOS five-day Sortino top-minus-bottom decile spread > 0 and its 95% block-bootstrap CI lower bound > 0.

If the primary IC mean is non-positive or its CI is wholly below zero, reject the incremental-predictive-content hypothesis. Otherwise, when both promotion conditions are not met, disposition is inconclusive. No disposition from this study is a trading-alpha promotion.

## Safety and scope boundaries

No changes to existing Sortino matrix, OOS grid, daily-rebalance grid, cadence grids, prior experiment reports, equity curves, result ledgers, workflow schedules or external automation. All outputs live under this new experiment ID only. No live trading or forward paper simulation. No fees/funding/execution assumptions are required for a forecast diagnostic; even a positive signal must pass a separate preregistered point-in-time chronological net-of-cost portfolio experiment before any alpha claim.