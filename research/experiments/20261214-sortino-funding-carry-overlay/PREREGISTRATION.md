# Preregistration — Sortino-ranked long/short portfolio with realized MEXC funding carry

**Status:** frozen before strategy outcome calculation  
**Freeze timestamp:** 2026-12-14T20:05:00Z  
**Source:** MEXC acquisition run 48133793141 / artifact 16212166674  
**ZIP SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Claim class:** historical portfolio attribution / exploratory strategy test; not live or paper trading, causal evidence, or validated alpha.

## Hypothesis

A daily cross-sectional long/short portfolio formed from trailing 60-return Sortino rankings will earn **positive net realized funding carry** while holding its positions. Adding the actual funding cash flows to the price-return spread will therefore improve the gross portfolio return and risk-adjusted performance.

The directional prediction is that total funding contribution to the long/short book is positive. Positive funding rates debit longs and credit shorts; negative rates do the reverse. Funding is strictly a realized cash-flow outcome after positions are selected. It is never a predictor or ranking input.

## Distinction from prior funding work

This is not a funding-rate forecast, funding-sign predictor, event-transition study, interval-normalization test, or cross-sectional funding-ranked strategy. It tests the realized funding P&L of a portfolio selected solely from lagged price returns. The earlier unresolved funding publication-time limitation therefore does not license use of funding as a signal, but does not prevent accounting for observed settlement cash flows on positions already held.

## Universe and data pipeline

- Reconstruct the exact active MEXC cross-margin perpetual cohort from the pinned raw catalogue: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.
- Preserve all 1,167 eligible contracts, all asset categories, quote/settlement denominations, ragged histories, the two zero-candle symbols and six quarantined OHLCV rows in the source audit. Do not repair, interpolate or silently delete them.
- The pinned cohort contains 1,095 USDT-settled contracts. The primary portfolio uses this settlement cohort only because it permits a common USDT notional and cash-flow ledger without inventing conversion rates for BTC, SOL, ETH, XRP, ADA, AVAX, LTC, DOGE, LINK, USDC or USD1 settlement. This is a portfolio-accounting restriction, not a crypto/category filter: USDT-settled equity, commodity and other contracts remain eligible. Report the full 1,167 universe and the exact 72 non-USDT settlement exclusions.
- Use the existing QFR MEXC acquisition lineage, per-instrument candle/funding files, coverage.csv, raw catalogue and source hashes. The BAB runner's reusable principles are per-instrument rolling-history refresh, resume from persisted data, instrument-level readiness/error records and fail-closed source handling. Do not copy its paper-account, beta signal, execution adapter, crypto/proxy exclusions or account-specific USDT eligibility rules. Its runner depends on a sibling `engine` package and is not a standalone historical funding collector. QFR's pinned acquisition already covers more instruments and contains historical funding.
- No new MEXC requests, workflow edits/dispatches, future capture, credentials, schedules or external automation changes. Only the exact pinned offline artifact may be used.

## Signal and portfolio

- Signal decision time (T): UTC boundary after the latest completed daily candle.
- For each eligible symbol, compute simple close-to-close returns from the last 61 consecutive observed daily candles ending at (T), producing 60 completed returns. Do not forward-fill; any missing daily bar in the formation window makes that symbol unavailable on that date.
- Long score: Sortino of normal asset returns over the 60 observations. Short score: Sortino of inverted returns over the same 60 observations. Target return is zero; downside deviation is (sqrt{mean(min(r,0)^2)}); annualization is (sqrt{365}). A zero downside denominator is represented explicitly as signed infinity based on mean return, and zero mean as zero. There is no positive-Sortino cutoff.
- Rank all signal-ready USDT-settled contracts. Long the top 30% by normal-return Sortino; short the top 30% by inverted-return Sortino. Use deterministic ascending-symbol tie breaks. No overlap, beta-neutrality or post-ranking exclusion is permitted; if long/short overlap occurs, record the date as portfolio-construction failure rather than substituting candidates.
- Equal-notional weighting: 1.0x NAV long and 1.0x NAV short, 2.0x gross, initially dollar-neutral. Rebalance daily at the UTC close boundary. No leverage escalation, stops or account simulation.
- A date is evaluable only if the entire selected book has a valid next daily candle for its price return and the funding source coverage brackets the full holding interval. If any selected name lacks coverage, exclude the whole date and report it; do not replace the name or use a reduced book. Price-only and price-plus-funding comparisons use the exact same dates and weights.

## Return and funding accounting

- Price return for each position: next completed close / signal close - 1. Long contribution is positive asset return; short contribution is its negative.
- Funding holding interval is strictly open: (T < settleTime < T+24h). Events exactly at entry or exit are excluded. Use every observed settlement in the interval; do not assume a universal 8-hour schedule, interpolate, or forward-fill.
- Long funding contribution per unit notional is (-sum fundingRate); short contribution is (+sum fundingRate). Positive funding means longs pay shorts. Apply funding rates to the position's entry notional as a daily-open notional proxy because no intraday mark/index history is present. This is an approximation, not exact settlement-time mark-to-market.
- Report long price, short price, combined price spread, long funding, short funding, combined funding and combined gross return separately.
- Charge daily weight turnover including initial entry, each rebalance and terminal close. Cost sensitivity uses 8 bp fee per traded notional side and slippage of 0, 2.5, 5 and 10 bp per traded notional side. The 8 bp fee is a standardized research assumption, not verified historical fee data. Do not claim observed spread/depth/market impact.

## Sample, split and metrics

- Data end: last complete source candle / funding coverage boundary in the pinned artifact.
- Formation lookback: fixed 60 completed daily returns.
- Chronological development: evaluable dates before 2026-07-01.
- Exploratory chronological validation: evaluable dates from 2026-07-01 through the last evaluable date in the archive. This is not a pristine holdout because the source panel has prior repository exposure.
- Primary metric: mean daily combined funding contribution to NAV, with date-level 7-calendar-day circular moving-block bootstrap (5,000 draws; seed 20261214) for a 95% interval. Also report total additive funding contribution and the fraction of dates with positive carry.
- Secondary metrics: gross price spread, price-plus-funding gross return, net return at each cost sensitivity, annualized arithmetic return/volatility, Sharpe, Sortino, additive-NAV maximum drawdown, turnover, leg-level attribution, settlement event counts and cross-sectional breadth.
- No parameter search, alternate Sortino windows, portfolio widths, holding periods, funding filters, category/quote subgroups or post-hoc sign changes. Do not tune on validation.

## Decision rule

- **Carry hypothesis advances** only if the primary mean funding contribution is positive and its 95% date-block interval is wholly above zero in the exploratory validation period, with directionally consistent development evidence.
- **Strategy-level advance** additionally requires positive validation net return at the 8 bp fee + 5 bp slippage per side base case and non-fragile cost sensitivity. Otherwise the result is rejected or inconclusive; positive gross funding alone is not alpha.
- Any result remains limited to the pinned current-active survivor cohort and is not proof of complete historical MEXC universe coverage or executable capacity.

## Integrity and prohibitions

- Verify the exact archive SHA-256 and every used candle/funding member hash against coverage.csv.
- Keep source acceptance and historical-universe acceptance at NOT_ESTABLISHED.
- Do not access protected separate 256-panel indices 584–730.
- No new MEXC requests, workflows/dispatches/edits, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.
- No strategy promotion. Independent reproduction must rebuild the portfolio from raw per-symbol files using a materially separate implementation and reproduce headline dates, weights, cash flows and metrics.
