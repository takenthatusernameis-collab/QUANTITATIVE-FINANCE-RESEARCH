# Fixed BTC/ETH MEXC perpetual strategy pilot

**Disposition: exploratory only. No strategy is validated or approved for deployment.**

This is a fixed-symbol time-series experiment using BTC_USDT and ETH_USDT MEXC USDT perpetual contracts selected before the strategy comparisons. It is not a cross-sectional study, does not rank or represent the MEXC universe, and cannot establish generalizable MEXC-wide performance.

## Data admitted

The pilot uses four independently hash-verified compressed extracts from the MEXC recovery Actions artifact `16097339015` (ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`).

| Input | BTC_USDT | ETH_USDT |
|---|---:|---:|
| Daily candles | 2,167 | 2,167 |
| Candle interval | 2021-01-01 to 2026-12-07 UTC | same |
| Funding events | 1,618 | 1,618 |
| Funding interval | 2025-06-16 to 2026-12-07 UTC | same |
| OHLC / timestamp validation | Pass | Pass |
| Funding page / count reconciliation | Pass | Pass |

Each series has no missing daily bars within the returned range. The common full price-history evaluation begins 2021-07-21 after the 200-bar warm-up and spans 1,965 open-to-open intervals. Funding is included only in the 538-interval period 2025-06-17 to 2026-12-07. It is not imputed before the funding archive begins.

The latest catalogue snapshot reports both contracts as enabled perpetuals, but `openingTime` is absent for both and historical delisting/eligibility remains unresolved. Source and historical-universe acceptance therefore remain `NOT_ESTABLISHED`. The two symbols were fixed in advance; no claim is made that they represent the wider contract population.

## Frozen calculation conventions used in this exploratory screen

- A signal is calculated from the completed prior daily close and is executed at the next daily open. P&L is measured open-to-open, one interval at a time.
- Contract quantities remain fixed between signal changes. A resize trades only the difference between target notional and current marked notional; reversals and terminal flattening include closing/opening turnover.
- Portfolio P&L and reported returns are measured additively against initial capital, not compounded by reinvesting each day's return. Gross exposure can therefore drift relative to cash equity.
- A 20% volatility-target variant uses prior 20-day close-to-close realized volatility and is capped at 1x initial capital. It is a sizing comparison, not a separately validated strategy.
- The assumed cost scenario is an 8 bp taker fee plus 5 bp slippage per side. MEXC's API Futures product launched on 2026-03-31 and the 8 bp API taker fee was announced effective 2026-06-01. Applying that rate to earlier years is a stress proxy, not historical fee evidence; slippage is assumed, not measured.
- Funding is booked only as a realized cash flow after the settlement event time. The daily opening price is used as a notional proxy because intraday settlement-time marks are unavailable. MEXC's funding endpoint does not supply a publication/availability time in this dataset, so funding is not used as a predictive feature.
- When the modeled fixed-capital path exhausts initial equity, performance is capped at -100% and the path stops. This is not a margin or liquidation model.

## Principal results

The full-history results below include the stated trading-cost scenario but exclude funding before 2025-06-17; they are not fully net perpetual returns. The recent window includes funding events.

| Rule | Contract(s) | Full-history return | Full Sharpe | Full max drawdown | Recent funding-inclusive return | Recent Sharpe | Recent max drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| 50-day time-series momentum | BTC_USDT | +152.3% | 0.51 | -41.7% | +28.0% | 0.46 | -50.7% |
| 50-day time-series momentum | ETH_USDT | +205.4% | 0.54 | -56.5% | +113.0% | 1.13 | -34.5% |
| 50-day relative-strength long/short pair | BTC/ETH | -6.9% | -0.06 | -57.3% | +23.3% | 0.71 | -13.6% |

The 50-day trend rules are the strongest candidates in this screen, but the drawdowns are substantial and the calendar slices vary considerably. The same-sample comparison over multiple lookbacks creates selection bias: 50 days was not preregistered or evaluated on an untouched holdout.

### Volatility-targeted trend comparison

| Rule | Contract | Full price-only return | Full volatility | Full Sharpe | Full max drawdown | Recent funding-inclusive return | Recent volatility | Recent Sharpe | Recent max drawdown |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 50-day momentum, 20% volatility target | BTC_USDT | +53.2% | 23.2% | 0.43 | -22.1% | +5.4% | 23.6% | 0.15 | -29.6% |
| 50-day momentum, 20% volatility target | ETH_USDT | +75.0% | 23.8% | 0.59 | -32.1% | +36.7% | 25.5% | 0.98 | -14.4% |

The reduced drawdowns come with lower returns and do not establish that the risk-target overlay is superior. It remains a separate candidate for formal testing.

### Comparators and rejected directions

- Buy-and-hold returned +55.4% for BTC and -20.1% for ETH over the full price-history window. The 20-day momentum rule returned +90.9% for BTC but depleted modeled capital for ETH; the 100-day rule depleted modeled BTC capital but returned +137.8% for ETH. These failures are reported as capital depletion, not hidden.
- A static equal-dollar long-BTC/short-ETH pair returned +37.5% over full price history and -6.6% in the recent funding-inclusive period. The dynamic 50-day relative-strength pair is negative over full history and positive only in the recent segment. It is not beta-neutral, and its legs are only dollar-neutral at entry before their notionals drift.
- The tested 180-day rolling-regression residual mean-reversion rule returned -2.9% in the recent funding-inclusive period, Sharpe -0.19, max drawdown -14.6%, with only six entries and 29.9% time in market. Do not advance it.
- Five-day contrarian reversal and the tested 50/200-day crossover were not competitive in the exploratory comparisons. Multiple comparisons were not corrected.

### Cost sensitivity

All cases include the 8 bp assumed taker fee per side; slippage is varied per side.

| Slippage per side | BTC 50-day trend | ETH 50-day trend | BTC/ETH pair |
|---:|---:|---:|---:|
| 0 bp | +164.5% | +215.5% | +4.5% |
| 2.5 bp | +158.4% | +210.4% | -1.2% |
| 5 bp | +152.3% | +205.4% | -6.9% |
| 10 bp | +140.2% | +195.2% | -18.4% |

The pair result is not robust to the chosen slippage scenario. The two single-contract trend rules are less sensitive in this coarse stress test, but actual market impact and capacity were not measured.

## Decision and next research step

1. **Advance to formal validation:** 50-day single-contract time-series momentum, separately for the two fixed MEXC contracts.
2. **Test as a distinct overlay:** the 20% volatility-targeted sizing rule, with an explicit risk/return comparison to the unscaled strategy.
3. **Do not advance yet:** the BTC/ETH relative-strength pair; full-history performance is negative and the recent positive segment is insufficient. Do not advance the tested residual mean-reversion rule.
4. Before further tuning, preregister exact parameters, decision/execution timing, baselines, costs, metrics, and falsification criteria. Use genuinely future observations as they accrue for an untouched validation period. Do not retune against the calendar diagnostics in this report.
5. Keep the cross-sectional strategy factory available for later work, but admit those experiments only when the full point-in-time MEXC universe needed by their claim has passed acceptance.

## Outstanding limitations

- Historical opening/listing and delisting status is not independently established for either contract. The two-contract result cannot be generalized to all MEXC perpetuals.
- No funding data exists before 2025-06-16, so full-history returns omit funding and are not fully net perpetual performance.
- Historical fee schedules and historical slippage are absent. The 8 bp rate and 5 bp slippage are scenario assumptions, not realized execution evidence.
- Daily OHLC data cannot model intraday fills, execution at the exact funding settlement price, order-book capacity, market impact, contract minimums, margin requirements or actual liquidation. The strategy cash-equity depletion stop is not a liquidation simulation.
- The tested parameters were selected after comparative inspection of the same sample. No result here is an untouched out-of-sample finding.
- Funding settlement timestamps are not funding publication/availability timestamps; no predictive use is supported.

## Reproducibility and source references

A runnable Python-standard-library pilot, 12 deterministic tests, machine-readable result output and the four hash-pinned compressed source extracts are packaged together in the reproducibility archive delivered with this handoff. The source subset is derived from MEXC historical recovery artifact `16097339015`; no new MEXC network request was used for this strategy screen.

MEXC references: [API Futures launch notice (31 March 2026)](https://www.mexc.com/announcements/article/introducing-api-futures-trading-on-mar-31-2026-17827791534551); [API Futures fee update (8 bp taker fee effective 1 June 2026)](https://www.mexc.com/announcements/article/updates-to-api-futures-trading-fees-jun-1-2026-17827791535742).
