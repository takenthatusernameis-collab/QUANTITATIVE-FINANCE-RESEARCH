# Independent audit — MEXC 50-day momentum turnover defect

**Completed:** 2026-12-08  
**Audit scope:** offline replay of pinned MEXC recovery artifact only  
**Disposition:** MATERIAL ACCOUNTING DEFECT FOUND; correction committed; result regeneration remains pending  
**No MEXC requests, final-segment outcomes, paper trading or live activity.**

## Executive finding

The frozen parent task explicitly specifies **4.0x initial-NAV turnover per one-day 2.0x-gross long/short interval**: 2.0x to open the long/short book and 2.0x to close it. The implementation instead calculated drift-aware netted weight changes, reporting mean validation turnover of only 0.545062x and charging materially lower fees and slippage. It also separately added a terminal close, which did not cure the missing full close/re-open turnover at every daily roll.

This is a material mismatch with the preregistered cost specification. The lower-cost results previously published in `RESULTS.md`, `RESULTS.json` and the old daily CSV are superseded. The strategy remains rejected; the corrected costs make the rejection substantially stronger.

## Independent source and cohort verification

The exact recovery artifact was downloaded from Actions run 47902763003, artifact 16097339015.

| Check | Independent result |
|---|---|
| ZIP SHA-256 | `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6` — match |
| coverage.csv SHA-256 | `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f` — match |
| raw contract detail SHA-256 | `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51` — match |
| catalogue snapshot SHA-256 | `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50` — match |
| selected cohort | 256 exact MEXC USDT perpetual identities |
| sorted-symbol digest | `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0` — match |
| raw selected candle/funding members | 512 hashes checked; zero mismatches |
| raw contract identity | 256/256 selected symbols matched unique raw perpetual records |

The cohort was reconstructed from the pinned coverage using the fixed performance-independent data-quality gates: USDT perpetual identity, at least 730 daily rows, no internal daily gaps, at least 365 elapsed days of funding, reconciled funding counts and zero funding duplicates. The resulting exact sorted-symbol digest matches the frozen task.

The source gate passes for the pinned survivor cohort only. `source_acceptance` and `historical_universe_acceptance` remain `NOT_ESTABLISHED`.

## Independent calculation

A separate calculation was implemented from the raw compressed per-symbol candle and funding files. It did not import the repository's momentum implementation for signal, portfolio, price, funding or turnover calculations.

- 50-calendar-day close momentum: `close[t] / close[t-50] - 1`.
- Stable rank tie-break: ascending symbol.
- Long top 64 and short bottom 64, equal `1/64` weights.
- Signal at close, entry at `t+1` open, exit at `t+2` open.
- Validation indices 438–581 inclusive: 144 observations.
- Fully funded development indices 191–435 inclusive: 245 observations.
- No outcome access to indices 584–730.
- Funding milliseconds were converted to nanoseconds before comparison to the UTC calendar. Strict `entry < settlement < exit` boundaries were used; exact-boundary settlements were excluded. Funding notional remains the disclosed daily-open proxy.

The independent replay reproduces the old, under-costed validation return `-0.35704161863853523` to floating-point precision when it intentionally uses the implementation's drift-netted turnover. This is a useful reconciliation: price and funding calculations match; the material discrepancy is turnover/cost accounting.

## Correct turnover interpretation and corrected results

The frozen task requires full close plus full open at each daily roll. For a 2.0x gross LS book:

- Long leg: 1.0x open + 1.0x close = 2.0x turnover per interval.
- Short leg: 1.0x open + 1.0x close = 2.0x turnover per interval.
- Combined: **4.0x turnover per interval**.

At 8 bp fees and 5 bp slippage per traded notional side, each validation interval incurs 0.0052 initial-NAV units of assumed cost. Across 144 intervals, total cost is 0.7488.

| Corrected validation component | Initial-NAV units |
|---|---:|
| Long + short price P&L | -0.3095617171 |
| Realized funding | +0.0545557656 |
| Fees (4x × 8 bp × 144) | -0.4608000000 |
| Slippage (4x × 5 bp × 144) | -0.2880000000 |
| **Corrected LS net return** | **-1.0038059514** |

Corrected validation statistics (additive initial-NAV accounting):

- 144 observations; mean daily net `-0.0069708747`.
- Annualized arithmetic mean `-2.54437`; annualized volatility `0.24428`; daily Sharpe `-10.41584`.
- Additive maximum drawdown `-1.03520`; win rate `27.78%`.
- HAC/Newey–West lag-7 t-statistic `-6.54481` (p approximately `5.96e-11`).
- Circular block bootstrap, length 7, 5,000 replicates, seed `20261209`: 95% CI for daily mean `[-0.00907953, -0.00485981]`.
- Mean gross/net exposure 2.0x / 0.0x; mean turnover 4.0x.

Leg attribution at 5 bp slippage:

| Component | Long | Short |
|---|---:|---:|
| Price P&L | -0.3537449788 | +0.0441832618 |
| Funding | +0.0757237500 | -0.0211679844 |
| Fees | -0.2304000000 | -0.2304000000 |
| Slippage | -0.1440000000 | -0.1440000000 |
| **Net** | **-0.6524212288** | **-0.3513847226** |

Both legs are negative after the frozen full-round-trip costs.

Corrected controls, same 144 validation intervals and 5 bp slippage:

| Control | Corrected additive net return |
|---|---:|
| Long-only top-64 | -0.6524212288 |
| Short-only bottom-64 | -0.3513847226 |
| 1x daily-rebalanced equal-weight cohort | -0.4207035207 |
| Passive price-only HODL | -0.1742188461 |

The corrected LS result underperforms the 1x rebalanced cohort by approximately 0.5831024 initial-NAV units. The benchmark is not beta-matched.

Fully funded development LS at 5 bp: `-1.3507189200` over 245 observations. The prior development and validation conclusions remain negative, with the corrected costs.

Cost sensitivity for validation LS:
- 0 bp slippage: `-0.7158059514`
- 2.5 bp: `-0.8598059514`
- 5 bp: `-1.0038059514`
- 10 bp: `-1.2918059514`

These figures are corrected offline calculations. The committed daily validation CSV and full metrics archive have not yet been regenerated under the corrected cost specification; the next agent task requires that publication step and a row-level audit.

## Validation-series checksum reconciliation

The committed `VALIDATION_DAILY.csv` is 18,176 bytes and its actual SHA-256 is exactly `777cdba1b8f5be59a165c2515a8c94210369562b189899d3517a89179f1e8a3a`, matching the source manifest. The independent six-decimal serialization hash `b489b69a6a8c077fc90cf65e8c1fb871d71ab4c8992c418308ecab984df877f4` is therefore a different byte serialization, not evidence that the committed file violates its manifest. The row-by-row value reconciliation is still required; it must compare the old daily series with an independent series at a declared numeric tolerance and then generate the corrected-cost daily series.

## Code correction committed

`research/mexc_50d_momentum.py` now charges full entry plus exit turnover per interval for every portfolio and no longer adds a second terminal close. A deterministic test file asserts 4.0x LS turnover and 2.0x turnover for a 1x long-only or equal-weight cohort book. The new tests have been committed but were not executed in this local container; inspect GitHub CI before treating them as passed.

## Decision and next step

The frozen 50-day momentum rule remains **REJECTED for this fixed 256-contract current-catalogue survivor cohort**. No parameter tuning, final-segment access, MEXC request, paper trading, live trading, capital deployment, future-data capture or workflow/automation change occurred.

The remaining audit task is to run the corrected implementation from the pinned raw artifact, regenerate all result artifacts and the daily series, independently compare the prior 144 rows, run the full deterministic suite, reconcile all checksums and close the audit. Do not reopen or tune the hypothesis. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.
