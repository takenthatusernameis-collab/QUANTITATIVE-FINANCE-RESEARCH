# MEXC one-day cross-sectional reversal replication — results

**Disposition: REJECTED FOR THIS FIXED 256-CONTRACT CURRENT-CATALOGUE SURVIVOR COHORT.** This is a bounded venue replication, not a novelty claim and not evidence about the complete historical MEXC universe.

## Source gate and reproducibility

- Recovery artifact `16097339015`, run `47902763003`; ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- `coverage.csv` SHA-256 `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Raw MEXC contract detail SHA-256 `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`.
- Catalogue snapshot SHA-256 `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- Frozen 256-symbol digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`; 1,184 unique raw contract records, one exact record per selected symbol.
- All 256 selected symbols have 731 contiguous daily bars in the common window 2024-12-07 through 2026-12-07; every selected candle/funding member hash and row count reconciled to `coverage.csv`.
- 679,301 funding observations; common earliest-history boundary across the cohort: `2025-06-16T16:00:00Z`. Each selected contract has at least 365 days of settled funding history and reconciled page/row counts.
- Timestamp order, duplicates, UTC daily bars, OHLC invariants, positive volume, funding symbol/time/rate consistency and strict event ordering passed.

This is a fixed, performance-independently selected current-catalogue survivor cohort. The catalogue endpoint does not establish independent exhaustiveness; historical listing/delisting completeness and funding publication-availability timestamps remain unresolved. `source_acceptance` and `historical_universe_acceptance` therefore remain **NOT_ESTABLISHED**. The result cannot be generalized to the full MEXC perpetual universe.

## Frozen method

At completed close *t*, rank all 256 contracts by previous-day close-to-close return `close[t]/close[t-1]-1`, ascending with symbol-ascending tie-breaks. Long the 64 losers and short the 64 winners at equal 1/64 initial-NAV weights; gross exposure 2.0x, net dollar exposure zero. Enter at open *t+1*, exit at open *t+2*, daily non-overlapping rebalance. Controls are long-only losers, short-only winners, a 1x daily-rebalanced equal-weight cohort and passive equal-weight price-only HODL.

Funding is included only for settled events strictly inside the open-position interval, with daily-open notional as a proxy; positive rates debit longs and credit shorts. Funding is not a predictor. Fee assumption is 8 bp per traded notional side; slippage scenarios are 0, 2.5, 5 and 10 bp per traded notional side. A one-day 2x gross long/short portfolio turns over 4x initial NAV per interval (open 2x + close 2x), so fee-only cost is 32 bp per interval. Slippage is assumed, not measured.

Returns are additive against initial NAV, not compounded account returns. Validation is prior-repository-exposed and exploratory, not pristine OOS. The final 147 bars (indices 584–730) were not passed to outcome calculations; evaluation arrays were truncated at the final validation exit (index 583).

## Frozen chronology

| Segment | Signal indices | Observations | Treatment |
|---|---:|---:|---|
| Development | 1–435 | 435 | Price and costs only; funding excluded, not assumed zero |
| Fully funded development | 191–435 | 245 | Funding included |
| Validation | 438–581 | 144 | Funding included; exploratory due to prior exposure |
| Final segment | 584–730 | 147 bars | Not used for outcomes |

## Results at 8 bp fee + 5 bp slippage per traded side

| Portfolio | Additive return | Daily Sharpe | Additive max drawdown | Win rate |
|---|---:|---:|---:|---:|
| Long 64 prior-day losers / short 64 winners | -0.7204 | -0.342 | -0.7238 | 38.2% |
| Long-only loser control | -0.4436 | -0.112 | -0.5592 | 49.3% |
| Short-only winner control | -0.2768 | -0.066 | -0.4381 | 49.3% |
| 1x daily-rebalanced equal-weight cohort | -0.0876 | -0.023 | -0.3936 | 50.0% |
| Passive equal-weight price-only HODL | -0.1742 | — | — | — |

The strategy underperformed the 1x equal-weight daily-rebalanced cohort by -0.6328 initial-NAV units. The benchmark is not beta-matched. At 5 bp slippage, mean daily attribution was:

| Component | Long leg | Short leg | Combined |
|---|---:|---:|---:|
| Price P&L | -0.000761 | 0.001212 | 0.000451 |
| Realized funding | 0.000280 | -0.000534 | -0.000254 |
| Fees | -0.001600 | -0.001600 | -0.003200 |
| Slippage | -0.001000 | -0.001000 | -0.002000 |
| **Net** | **-0.003080** | **-0.001922** | **-0.005003** |

The long loser leg loses on price on average. The short winner leg has positive price contribution, but negative funding and turnover costs more than offset it. Neither leg is net-positive. The largest absolute validation day contributed 5.9% of the sum of absolute daily returns, so the negative aggregate is not driven by one isolated observation.

## Cost sensitivity — main long/short portfolio

| Slippage per traded side | Validation additive return |
|---:|---:|
| 0 bp | -0.4324 |
| 2.5 bp | -0.5764 |
| 5 bp | -0.7204 |
| 10 bp | -1.0084 |

Even at zero slippage, the strategy loses -0.4324 after the frozen 8 bp fee assumption. The fully funded development subset returns -1.0229 at 5 bp slippage; the full development price-and-cost-only sample returns -1.9269. The direction is consistently negative across development and validation.

## Validation uncertainty and diagnostics

- 144 validation observations; mean daily net return `-0.005003`.
- Newey–West/HAC lag 7 t-statistic `-5.686` (SE `0.000880`).
- Circular block bootstrap: 5,000 replicates, block length 7, seed `20261209`; 95% CI for daily mean `[-0.006749, -0.003260]`.
- Mean gross/net exposure: `2.0x / 0.0x`; mean turnover `4.0x` per interval; maximum absolute single-name weight `1.5625%`; 128 holdings.
- All 14 deterministic tests passed. Repeated full offline replay regenerated `RESULTS.json` and `VALIDATION_DAILY.csv` byte-for-byte.

## Decision

**Reject this frozen one-day cross-sectional reversal replication for the pinned 256-contract cohort.** The validation net return is negative at every slippage scenario, negative at zero slippage after fees, the long loser leg fails directionally, the short winner leg is negative after funding and costs, and the portfolio materially underperforms the 1x equal-weight benchmark. The funded development subset is also negative. Do not tune sort width, holding period, universe, signal, funding treatment or cost assumptions to rescue it. This is a rejection of this specified replication on this cohort, not a universal rejection of crypto reversal or a claim about the full MEXC universe.

## Limitations

- Current-catalogue survivor cohort; no complete point-in-time historical universe or listing/delisting acceptance.
- Funding settlement timestamps are event times, not publication-availability timestamps.
- 8 bp fees are a fixed scenario assumption; 0/2.5/5/10 bp slippage scenarios are not measured fills.
- Daily OHLC cannot model intraday spread, depth, impact, borrow/short-side constraints, margin or liquidation.
- Prior repository exposure means validation is exploratory, not independent confirmation.
- Additive initial-NAV returns are not compounded account equity or an executable margin simulation.

## Reproduction

Run from this directory with the extracted pinned artifact and NumPy installed:

```bash
python run_reversal.py --source-dir /path/to/extracted-artifact --out ./reproduced --artifact-zip /path/to/mexc-historical-recovery-47902763003.zip
python -m unittest -v
```

The complete source, deterministic tests, machine-readable results, source manifest and daily validation CSV are also included in `REPRODUCIBILITY.zip`.

No new MEXC requests, final-segment evaluation, forward paper simulation, live trading or capital deployment occurred.
