# MEXC Amihud illiquidity-premium replication — results

**Task:** `MEXC-AMIHUD-LIQUIDITY-PREMIUM-2026-12-10`  
**Decision:** **INCONCLUSIVE — NOT ADVANCED**  
**Data mode:** offline replay of pinned MEXC recovery artifact; no new MEXC requests.

Machine-readable outputs: [RESULTS.json](RESULTS.json), [WEEKLY_RESULTS.csv](WEEKLY_RESULTS.csv), [AMOUNT_CLOSE_RATIO_OUTLIERS.csv](AMOUNT_CLOSE_RATIO_OUTLIERS.csv). Frozen inputs and dimensional checks: [PREREGISTRATION.json](PREREGISTRATION.json) and [SOURCE_GATE.md](SOURCE_GATE.md).

## Executive finding

The fixed 30-day Amihud-style factor did not show a stable liquidity premium. At 5 bp slippage per side, the 19-week exploratory validation produced **+1.48% additive initial-NAV net return**, weekly Sharpe **0.159**, HAC two-sided p **0.920**, and a 95% block-bootstrap weekly-mean interval of **[-1.17%, +1.35%]**. The 1x equal-weight weekly-rebalanced cohort benchmark returned **+3.65%** over the same validation intervals.

The development-to-validation leg pattern reversed. In the 35 fully funded development observations, the long-high-illiquidity leg lost **28.81%** while the short-low-illiquidity leg gained **59.11%**. In validation, the long leg gained **8.32%** and the short leg lost **6.83%**. The validation result is small, statistically imprecise and not consistent with the development leg attribution. The candidate is not advanced; this is not a rejection of liquidity-risk compensation generally.

## Source gate

- Pinned recovery artifact `16097339015`, ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256 `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Exact sorted 256-symbol digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Raw contract detail SHA-256 `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`; catalogue snapshot SHA-256 `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- Exact symbol-to-raw-contract reconciliation passed for all 256 instruments: USDT quote/settlement, perpetual product type and contractSize. Eleven distinct contractSize values were used. All 256 selected candle-member hashes matched the pinned coverage file.
- 256 symbols × 731 daily bars = **187,136** symbol-bars; 679,301 funding rows were read from the same artifact.
- All 187,136 amount/volume values were positive and finite. For every bar, `amount / (vol × contractSize)` (implied transaction VWAP) fell inside that bar's [low, high] range. Median `amount / (vol × contractSize × close)` was 1.00167; mean 1.00337.
- 213 bars (0.114%) differed from close by more than 20%; eight differed by more than 50%. All remained within their OHLC range and were retained; see [AMOUNT_CLOSE_RATIO_OUTLIERS.csv](AMOUNT_CLOSE_RATIO_OUTLIERS.csv).

Official MEXC Futures [REST K-line documentation](https://mexcdevelop.github.io/apidocs/contract_v1_en/#k-line-data) includes `amount` in the response example but omits an explicit denomination in its response-parameter table. The official Futures WebSocket K-line specification describes `a` as total transaction amount and `q` as total transaction volume; contract detail supplies base/quote/settlement coins and contractSize. The full contractSize/OHLC dimensional check supports interpreting amount as USDT notional for this pinned USDT-settled perpetual cohort. The REST field-level currency label remains a documentation limitation.

**Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.** This is a fixed current-catalogue survivor cohort, not a historically representative MEXC universe. No Spot API definition was used.

## Frozen method

- Daily ILLIQ = `abs(close-to-close return) / amount`; signal is the arithmetic mean of the prior 30 completed daily observations, ending at weekly close (t).
- Long highest-ILLIQ 64, short lowest-ILLIQ 64; equal-dollar weights, 1x long / 1x short / 2x gross. Deterministic symbol-order tie-breaking; no winsorization, parameter grid or subgroup search.
- Signal at close (t); enter next open (t+1); exit open (t+8), seven open-to-open intervals. Fixed weekly schedule begins (t=30).
- Development: 58 intervals. Because the first 23 are not fully funded, the full 58-observation development result is **price-and-cost-only** with funding excluded, not assumed zero. The 35 later development intervals are reported separately with funding. Validation: 19 intervals, funding observed.
- Funding uses exact settlement events strictly inside the open-position interval; positive rates debit longs and credit shorts. Daily-open notional is a proxy; settlement time is not publication time.
- Fees: 8 bp per traded notional side; slippage: 0, 2.5, 5 and 10 bp per side. These are assumptions, not verified historical fills. Entry, rebalance and terminal-close turnover are charged.
- Returns are additive fractions of initial NAV, not compounded account returns. Validation is exploratory and not pristine OOS; the panel was used in prior repository research. The final 147 bars were not used for outcomes.

## Results at 5 bp slippage per side

| Portfolio / period | n | Net cumulative | Weekly Sharpe | Additive max drawdown | Win rate |
|---|---:|---:|---:|---:|---:|
| Long/short — development, price/cost only | 58 | +30.25% | 1.057 | -18.21% | 58.6% |
| Long/short — fully funded development | 35 | +30.30% | 1.907 | -9.45% | 65.7% |
| Long/short — exploratory validation | 19 | +1.48% | 0.159 | -14.62% | 47.4% |
| 1x equal-weight rebalanced cohort — validation | 19 | +3.65% | 0.173 | -35.32% | 57.9% |
| Passive equal-weight HODL, price-only — validation | — | -7.62% | — | — | — |

The validation HAC 95% weekly-mean interval is **[-1.44%, +1.60%]**, with HAC p = **0.920**. The circular block-bootstrap 95% weekly-mean interval is **[-1.17%, +1.35%]**. The 2x-gross long/short strategy returned less than the 1x long-only rebalanced cohort benchmark; the comparison is not risk-matched.

### Leg and return attribution

- Full development, price/cost only: long-high-ILLIQ **-84.49%**, short-low-ILLIQ **+114.74%**.
- Fully funded development: long-high-ILLIQ **-28.81%** (price -45.73%, funding +18.29%); short-low-ILLIQ **+59.11%** (price +61.91%, funding -1.89%).
- Validation: long-high-ILLIQ **+8.32%** (price +1.29%, funding +7.99%); short-low-ILLIQ **-6.83%** (price -5.13%, funding -1.13%).
- Validation long/short combined: price **-3.84%**, funding **+6.86%**, fees **-0.95%**, slippage **-0.59%**, net **+1.48%**. The small positive result is funding-driven and statistically indistinguishable from zero.

### Slippage sensitivity — long/short cumulative net

| Slippage per side | Fully funded development | Exploratory validation |
|---:|---:|---:|
| 0 bp | +31.18% | +2.07% |
| 2.5 bp | +30.74% | +1.78% |
| 5 bp | +30.30% | +1.48% |
| 10 bp | +29.42% | +0.89% |

## Decision and limitations

**INCONCLUSIVE — NOT ADVANCED.** The fully funded development result is dominated by the short-low-illiquidity leg, while the validation result reverses that leg pattern. Validation precision is weak, the confidence intervals span zero, and the 2x-gross portfolio does not beat the 1x rebalanced cohort benchmark. No further parameter changes or subgroup searches are authorized under this task.

The cohort is survivor-biased; historical listing/delisting completeness is not established. Funding publication availability is unknown; daily-open funding notional is a proxy. Daily OHLC cannot model spread, depth, impact, fills, borrow availability, margin or liquidation. The fee/slippage schedule is an assumption. No live trading, paper trading, capital deployment, future-data capture or new MEXC request occurred.

## Reproducibility

- Implementation: [mexc_amihud_illiquidity.py](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/research/mexc_amihud_illiquidity.py).
- Tests: [test_mexc_amihud_illiquidity.py](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/tests/test_mexc_amihud_illiquidity.py).
- Implementation SHA-256: `f3c6dd5e08bb8c25a9b345f8d94e06b7d270c252791e8d6b9c6d1ff21c9c4fc5`.
- Test SHA-256: `11e6019e7db342bcdc2ab14a771bda0cacb182dbb5b6c6588e5d21beb4e698e8`.
- Results JSON SHA-256: `cf9863992ec6bc2d5dce7207b267ded4b7a472a65b973cd3f508fde6a414103c`.
- Weekly validation CSV SHA-256: `0450274d0b26fca2a0aaacb4d81a48a6471386ecd82e2c79a3a930d2a46e27a1`.
- Amount/close outlier CSV SHA-256: `02050870abca6bdad8e2897c14fc54b58b3c77818786ea858e2dc470d0c3e6e6`.
- Eleven deterministic tests passed locally. Two independent offline replays produced byte-identical performance and CSV outputs; result manifests include the repository implementation/test hashes.
