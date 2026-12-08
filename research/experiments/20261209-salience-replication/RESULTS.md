# MEXC cross-sectional salience-factor replication — results

**Task:** \`MEXC-SALIENCE-REPLICATION-2026-12-09\`  
**Decision:** **INCONCLUSIVE — NOT ADVANCED**  
**Data mode:** offline replay of pinned MEXC recovery artifact; no new MEXC requests.

## Executive finding

The fixed salience direction (long lowest salience, short highest salience) did not produce a stable result. At 5 bp slippage per side, the 58-week development aggregate was +5.75%, but its first 23 weekly intervals lack funding history and therefore are not fully net-costed. Restricting development to the 35 weekly intervals after the common funding-history start gives +13.80%. The subsequent 19-week exploratory validation is **-2.31%**, with weekly Sharpe -0.291, 36.8% win rate and a 95% block-bootstrap weekly-mean interval spanning zero. The 1x equal-weight rebalanced cohort benchmark returned +3.65% over the same validation intervals.

The development/validation reversal, weak precision, short validation sample and benchmark underperformance do not support advancing the factor. This is an inconclusive external single-venue replication, not a rejection of salience theory generally.

## Input integrity and scope

- Recovery artifact \`16097339015\`, run \`47902763003\`; ZIP SHA-256 \`901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6\`.
- Coverage CSV SHA-256: \`e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f\`.
- All 512 selected per-symbol compressed candle/funding members matched their coverage SHA-256 values.
- Exact pinned cohort: 256 symbols; sorted symbol-set SHA-256 \`79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0\`.
- 347,594 candle rows and 679,301 funding rows; common daily calendar 2024-12-07 through 2026-12-07 (731 bars).
- Compact-panel byte hashes were not recomputed because the study used the original pinned recovery archive, not the derived compact panels. The archive digest, coverage digest and every selected raw member digest were independently verified.
- Source acceptance and historical-universe acceptance remain \`NOT_ESTABLISHED\`. This is a fixed current-catalogue survivor cohort, not a historically representative MEXC universe.
- Common funding coverage begins 2025-06-16 16:00 UTC. The first 23/58 development holding intervals precede that common start and cannot be treated as zero-funding intervals. Full-development figures are therefore labelled incomplete for funding; a 35-observation fully funded development subset is reported separately. All 19 validation intervals fall inside common funding coverage.

## Frozen method

- Published behavioral salience factor replication; fixed 30-day window, theta 0.1 and delta 0.7. No parameter grid, alternate benchmark or post-validation tuning.
- Daily simple return for each contract; equal-weighted 256-contract cohort reference return each day; salience \`abs(r_i-r_bar)/(abs(r_i)+abs(r_bar)+0.1)\`; descending daily salience ranks; normalized \`0.7**rank\` weights; \`ST = weighted_mean(return) - mean(return)\`.
- At each weekly close, long the lowest-ST 64 and short the highest-ST 64, equal-dollar weighted; 1x long, 1x short, 2x gross.
- Signal at close t, enter next open t+1, exit open t+8; seven open-to-open intervals. Fixed schedule begins t=30, every seven bars.
- Development: first 438 bars (58 weekly observations). Fully funded development subset: 35 observations from the first common funding window onward. Exploratory validation: next 146 bars, 19 complete weekly observations. The boundary-crossing interval was omitted. The final 147 bars were not read for outcomes.
- Funding uses exact settlement event timestamps strictly inside the open-position interval; events exactly at entry or exit open are excluded. Positive rates debit longs and credit shorts. Daily-open notional is the proxy; settlement time is not publication time.
- Fees: 8 bps per traded notional side; slippage: 0, 2.5, 5 and 10 bps per side. Entry, rebalance and terminal-close turnover are charged. These are assumptions, not verified historical fills or a current fee schedule.
- HAC/Newey–West lag 2 and circular block bootstrap, block length 2, 5,000 replicates, seed 20261209.
- Controls: long-only low-salience leg, short-only high-salience leg, 1x equal-weight weekly rebalanced cohort, passive equal-weight price-only HODL.

## Main results at 5 bps slippage

Returns are additive fractions of initial NAV, not compounded account returns.

| Portfolio / period | Weekly n | Net cumulative | Annualized arithmetic mean | Annualized vol | Weekly Sharpe | Additive max drawdown | Win rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Salience L/S — full development* | 58 | +5.75% | +4.83% | 25.30% | 0.204 | -21.60% | 50.0% |
| Salience L/S — fully funded development | 35 | +13.80% | +20.56% | 18.35% | 1.121 | -13.93% | 51.4% |
| Salience L/S — exploratory validation | 19 | -2.31% | -6.33% | 21.76% | -0.291 | -11.95% | 36.8% |
| Low-ST long-only — validation | 19 | +0.23% | +0.65% | 58.58% | 0.011 | -38.32% | 52.6% |
| High-ST short-only — validation | 19 | -2.53% | -7.53% | 57.33% | -0.121 | -30.26% | 47.4% |
| Equal-weight 1x cohort, weekly rebalanced — validation | 19 | +3.65% | +10.18% | 57.99% | 0.173 | -35.32% | 57.9% |
| Passive equal-weight cohort HODL, price-only — validation | — | -7.62% | — | — | — | — | — |

*The full-development number is not fully net-costed: the first 23 intervals have no common funding observations. Do not compare it as a complete net return. The 35-observation fully funded subset is the appropriate development funding-aware diagnostic, but it is still short and exploratory.

### Validation attribution

- Long-leg price contribution: -3.01%; long funding: +5.35%.
- Short-leg price contribution: +6.28%; short funding: -7.07%.
- Combined gross price contribution: +3.27%; net funding: -1.72%; fees including terminal close: 2.37%; slippage including terminal close: 1.48%; net: -2.31%.
- Long-only low-ST net: +0.23%; short-only high-ST net: -2.53%. Neither leg independently establishes the hypothesized effect.
- The L/S portfolio has 2.0x gross and approximately zero net dollar exposure by construction; this is not market- or factor-neutral. The 1x cohort benchmark outperformed it in validation.

### Uncertainty and cost sensitivity

- Validation HAC two-sided p = 0.805; weekly-mean 95% HAC CI [-1.086%, +0.843%].
- Validation circular block-bootstrap 95% weekly-mean CI [-1.360%, +1.087%].
- L/S validation cumulative net by slippage per side: 0 bp -0.82%; 2.5 bp -1.56%; 5 bp -2.31%; 10 bp -3.79%.
- Fully funded development-subset cumulative net by slippage per side: 0 bp +16.33%; 2.5 bp +15.07%; 5 bp +13.80%; 10 bp +11.27%.

The apparent positive fully funded development result does not persist in validation. The validation interval is only 19 weekly observations and has wide uncertainty. The strategy is not advanced.

## Reproducibility

- Implementation Git blob SHA-1: \`3794d4a2fb49d58547f9601ed4f6e594fab747ef\`.
- Test-suite Git blob SHA-1: \`e085dbb401788b2b13d7293c7eb5052749aa67ab\`.
- Results JSON SHA-256: \`7c7917d4a1eb205ff7d2cb8e1323a68e22beebb16c75e3b99f635963f48dd713\`.
- Validation CSV SHA-256: \`d831d32951b5eb76ca06b30cb935492579ee9595bc2476f7356d9e0c5a6fcee4\`.
- Two independent full regenerations produced byte-identical results JSON and validation CSV.
- Nine deterministic tests passed: exact source/cohort integrity; 30-day signal causality; finite signal; deterministic ties and 64/64 quartiles; schedule and split boundaries; strict funding event boundaries; final-147-bar non-use; monotonic transaction-cost effect; deterministic bootstrap metrics.

## Decision and limitations

**INCONCLUSIVE — NOT ADVANCED.** The factor's development-to-validation reversal, short validation, wide intervals, short-leg loss, and failure to beat the rebalanced cohort benchmark prevent promotion. No further parameter changes or subgroup searches are authorized under this task.

The cohort is survivor-biased; historical listing/delisting completeness is not established. Funding publication availability is unknown, and the early development period lacks common funding history. Daily OHLC cannot model spread, depth, impact, borrow availability, fills, margin or liquidation. Funding notional is a daily-open proxy. Additive fixed-initial-NAV accounting is not an executable account simulation. No forward paper trading, live trading, capital deployment, future data capture or new MEXC request occurred.
