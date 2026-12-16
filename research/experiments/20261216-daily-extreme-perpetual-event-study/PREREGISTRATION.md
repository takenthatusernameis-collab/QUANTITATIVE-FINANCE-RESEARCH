# Pre-outcome preregistration — daily extreme MEXC perpetual winners and losers

**Parent:** issue #139  
**Frozen:** 2026-12-16, before event-study forward outcomes were inspected  
**Input:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Status:** DESIGN_FROZEN; descriptive event study, not a trading strategy.

## Universe and evidence

- Build the coverage ledger from all 1,180 perpetual records in the pinned raw catalogue and their per-symbol coverage rows. Preserve all records, including non-cross-margin records, zero-row, failed, short-history, and unavailable histories, with reason codes.
- The ranking universe is the exact 1,167-member active cross-margin cohort: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol. Do not filter by category, quote/settlement asset, volume, age, or familiarity.
- The result is a current-catalogue active-cross-margin survivor-cohort study, not a historically complete or exhaustive MEXC universe. Report 13 catalogue records outside the ranking cohort and their exact exclusion reasons.
- Preserve the two zero-candle symbols and six quarantined OHLCV rows. Verify every included candle-member hash and the archive SHA/CRC. No interpolation, price repair, forward-fill, stale-price bridging, or protected 256-panel access.

## Frozen event definition

- Signal date t is a completed UTC daily candle close.
- Compute simple close-to-close return (C_t/C_{t-1}-1) only when both bars exist and timestamps differ by exactly 86,400 seconds; otherwise that symbol is not rankable on date t.
- Rank the entire eligible cross-section independently each date. Select exactly the maximum-return winner and minimum-return loser. Sort by symbol ascending for deterministic tie-breaking; record all ties, breadth, missingness and the max-minus-min return gap.
- Do not use any volume, price, category, quote, market-cap or top-N filter.

## Primary executable forward outcomes

- Selection is known only after close t. Enter at the next observed daily bar's open; never enter at close t.
- For horizons 1, 2, 3, 5, 7, 14 and 30 subsequent observed daily intervals, exit at the corresponding later observed bar's open. Horizon h=1 therefore uses the open of the next observed bar as entry and the following observed bar's open as exit.
- Preserve actual UTC entry/exit timestamps and elapsed hours. Observed-bar horizons do not imply that every interval is exactly 24 hours. If a required bar/open is missing or non-positive, that event/horizon is unavailable; do not bridge, fill or synthesize.
- Report winner and loser price returns separately, plus winner-minus-loser spread. This spread is a diagnostic, not a zero-cost strategy.
- Also report close-to-close forward paths from close t to close t+h as a clearly labelled non-executable descriptive sensitivity.

## Baselines and diagnostics

- Same-date equal-weight baseline over every rankable eligible contract with a valid corresponding forward horizon.
- Same-date top-decile and bottom-decile rank-bucket baselines, plus the middle 40–60% bucket.
- Report mean, median, quantiles, hit rate, 5th/95th percentiles, tail loss/gain, realized volatility, and elapsed-time distributions for each horizon.
- Use available high/low observations between entry and exit for maximum favourable/adverse excursion; retain event-side direction (winner as long, loser as short) and label these as path diagnostics, not realized fills.
- Report repeated-symbol concentration, category and quote/settlement breakdowns descriptively, cross-sectional breadth, ties, missingness and the winner/loser return gap.

## Chronology, inference and multiplicity

- Development signal dates: 2021-01-01 through 2023-12-31.
- Validation signal dates: 2024-02-01 through 2024-12-31.
- Later exploratory replication dates: 2025-02-01 through 2026-12-03. This later period is **not an untouched holdout** because the repository has prior research exposure to the same pinned archive and dates.
- Purge any event from a split if its 30-observed-interval outcome endpoint crosses that split's end. Keep at least a 30-calendar-day gap between signal-date split windows.
- Compute date-level winner, loser, spread and benchmark series. Use circular moving-block bootstrap with 30 date observations per block, 5,000 replications and seed 20261216. Report block intervals and effective independent block counts; do not treat event counts or repeated symbol selections as IID.
- Control the family of seven horizon comparisons separately for winner, loser and spread using Holm-adjusted two-sided bootstrap sign probabilities. No horizon selection after inspecting outcomes.

## Interpretation and boundaries

This is a descriptive event study of extremes, not evidence that winners continue or losers reverse. Do not infer fills, spreads, depth, funding costs, market impact or tradability from OHLCV. No validated alpha promotion. Source and historical-universe acceptance remain NOT_ESTABLISHED.

Use only the pinned offline archive. No new MEXC requests, workflow dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, protected-panel access, or schedule/cron/external-automation changes.

## Reproduction and tests

Use a distinct independent calculation path for the event counts and principal horizon tables. Add deterministic checks for daily return eligibility, ranking/ties, next-observed-open entry, horizon endpoints, ragged/missing bars, zero/invalid prices, no look-ahead, and deterministic byte-identical regeneration. Persist the full event ledger, coverage ledger, machine-readable results, readable report and source hashes.
