# MEXC 256-contract 50-day trend versus hold

**Disposition: broad exploratory screen only; neither strategy is validated.**

The screen includes all **256** data-eligible MEXC USDT-margined, non-stock perpetual contracts observed in the pinned 1,184-record catalogue. This is not an accepted historical universe.

## Earlier BTC/ETH pilot: direct HODL comparison

These two fixed-contract figures use the longer original 2021-07-21 to 2026-12-07 sample (not the 256-asset common window below). They use the same 8 bp taker fee + 5 bp assumed slippage per side. Recent values include realized funding from 2025-06-17.

| Contract | Window | HODL | 50d long/short | 50d long/flat |
|---|---|---:|---:|---:|
| BTC_USDT | 2021-07-21 to 2026-12-07, price-only | +55.4% | +152.3% | +136.9% |
| ETH_USDT | 2021-07-21 to 2026-12-07, price-only | -20.1% | +205.4% | +144.5% |
| BTC_USDT | 2025-06-17 to 2026-12-07, funding-inclusive | -61.9% | +28.0% | -20.4% |
| ETH_USDT | 2025-06-17 to 2026-12-07, funding-inclusive | -49.2% | +113.0% | +43.9% |

## Data eligibility

| Stage | Contracts |
|---|---:|
| Current catalogue rows | 1184 |
| USDT-margined, non-stock enabled perpetuals | 648 |
| Completed/reused candle sources | 647 |
| At least 730 daily candles | 276 |
| Gap-free, current daily series | 256 |
| Fully reconciled funding histories >=365 days | 256 |

Eligibility was based only on instrument/data quality, not past performance. We excluded non-USDT quote contracts, explicit stock futures, series under two years, 20 series with internal daily gaps, and one incomplete candle source. No top-N or volume ranking was imposed.

## Compared rules

- **HODL:** fixed 1x long position in every eligible contract, equal initial capital per asset; no periodic rebalance.
- **50-day trend, long/short:** positive trailing 50-day price momentum -> +1x, otherwise -1x; signal after prior close, execute next open.
- **50-day trend, long/flat:** positive momentum -> +1x, otherwise cash.
- All positions start with equal sleeve sizes, fixed quantity between signal changes, and terminal flattening. Portfolio gross exposure is 1x at entry. Each asset sleeve is capped at a 100% loss of its allocation; this is a conservative capital stop, not an exchange liquidation model.

Every strategy and HODL starts and ends at the exact same opens in each comparison window. Cost assumption is 8 bp taker fee + 5 bp slippage per side for the base case.

## Equal-weight portfolio results

| Window | Rule | Total return | CAGR | Sharpe | Max drawdown |
|---|---|---:|---:|---:|---:|
| Price-only common window | HODL | -75.6% | -53.2% | -1.04 | -76.5% |
| Price-only common window | 50d trend long/short | +5.5% | +2.9% | 0.08 | -51.5% |
| Price-only common window | 50d trend long/flat | -55.3% | -35.2% | -0.91 | -66.0% |
| Funding-inclusive common window | HODL | -53.9% | -40.9% | -0.68 | -66.0% |
| Funding-inclusive common window | 50d trend long/short | -8.2% | -5.6% | -0.17 | -46.7% |
| Funding-inclusive common window | 50d trend long/flat | -31.1% | -22.3% | -0.64 | -49.7% |

## Cross-sectional distribution versus HODL

| Window | Trend beating HODL | Median trend return | Median HODL return | Median excess | Median trend MDD | Median HODL MDD |
|---|---:|---:|---:|---:|---:|---:|
| Price-only | 157/256 (61.3%) | +10.2% | -89.3% | +90.6% | -85.1% | -92.2% |
| Funding-inclusive | 139/256 (54.3%) | -11.7% | -71.4% | +40.3% | -88.3% | -85.4% |

## Cost sensitivity

| Slippage / side | Window | HODL return | Trend L/S return | Trend L/F return |
|---:|---|---:|---:|---:|
| 0.0 bp | Price-only | -75.6% | +8.9% | -53.9% |
| 0.0 bp | Funding-inclusive | -53.8% | -6.0% | -29.8% |
| 2.5 bp | Price-only | -75.6% | +6.9% | -54.7% |
| 2.5 bp | Funding-inclusive | -53.9% | -6.8% | -30.3% |
| 5.0 bp | Price-only | -75.6% | +5.5% | -55.3% |
| 5.0 bp | Funding-inclusive | -53.9% | -8.2% | -31.1% |
| 10.0 bp | Price-only | -75.7% | +2.6% | -56.4% |
| 10.0 bp | Funding-inclusive | -54.0% | -11.3% | -32.2% |

## Interpretation

The all-asset comparison is the decisive HODL test for this observed data cohort. The individual asset CSV contains all 256 contracts and their same-window HODL, trend, drawdown, Sharpe, funding and transaction-cost figures. Do not select only the winners: the cross-sectional median, the equal-weight portfolio and the fraction beating HODL are the primary summaries.

The screen is exploratory because 50 days was chosen after inspecting BTC/ETH; 256 names introduce multiple-comparison risk, and today's enabled catalogue may have survivorship bias. A future validation must freeze a model without reselecting winners and preserve a separate future sample.

## Frozen operating assumptions

- No future leakage: prior completed daily close only; execution at next UTC daily open.
- Funding cash flows only after settlement event timestamps, with daily open as notional proxy; no funding predictor is used.
- 8 bp taker fee and 5 bp slippage per side are scenario assumptions; the historical schedule and actual slippage are not supplied.
- Returns are additive on fixed initial capital, not compounded by silently resetting notional to current NAV. Equal-weight portfolio uses isolated 1/256 capital sleeves; an exhausted sleeve is stopped at -100%.
- The price-only window excludes funding entirely. The recent window includes all available common funding from the selected contracts; the benchmark is perpetual HODL, not spot HODL.

## Limitations

- The 1,184-record MEXC contract endpoint is a single response without documented pagination or independent exhaustiveness proof. The 256 symbols are all qualifying records in this observed catalogue, not a proven complete MEXC historical universe.
- Selection uses an enabled-current-contract snapshot. The sample can exclude delisted or removed instruments; survivorship bias remains.
- Current catalogue openingTime is not a complete historical status/delisting archive. Each result is conditional on the directly observed candle period and fixed symbol identity.
- The 50-day parameter was selected from an earlier BTC/ETH exploratory comparison. This expansion is broader but not an untouched holdout and results are not adjusted for 256 simultaneous comparisons.
- Daily OHLC cannot model intraday execution, exact settlement-time price, order-book capacity, market impact, contract minimums, margin or actual liquidation. The per-symbol sleeve loss cap at 100% is a simplified capital stop, not MEXC liquidation mechanics.
- The common full price window excludes funding for its entire period because funding is not available at the start; it is not a fully net perpetual return. The recent window includes funding only from the common funding data start.
- The funding endpoint supplies settlement event timestamps, not publication/availability timestamps. Funding is not used as a predictive feature.
- The fee is a common stress assumption applied to the full window, not a verified historical fee reconstruction. Slippage is assumed, not observed.
- Perpetual long-hold is a funding-bearing benchmark, not a true MEXC spot buy-and-hold. No spot data is present in this input package.

## Reproducibility

Run: `python3 research/mexc_strategy_universe.py --output-dir research/experiments/20261207-data-eligible-crypto-usdt-perps`

The study is offline and uses only the committed, hash-pinned compact candle/funding panel. Source artifact ID `16097339015`, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
