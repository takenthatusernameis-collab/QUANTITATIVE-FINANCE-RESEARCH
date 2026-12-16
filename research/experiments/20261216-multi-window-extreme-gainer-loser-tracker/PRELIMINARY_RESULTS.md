# Preliminary offline results — multi-window extreme gainer/loser tracker

**Status:** PRELIMINARY_OFFLINE_RUN — the frozen 6×6 calculation and independent comparison have run, but durable full-ledger/code integration and repository validator acceptance remain pending.  
**Claim class:** descriptive forward-performance/event study; not predictive alpha or a trading strategy.  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Data and coverage

- Archive SHA-256 and ZIP CRC passed.
- All 1,180 candle-member and 1,180 funding-member SHA-256 values passed; funding row-count reconciliation passed for all members.
- 1,167 active cross-margin contracts retained; 1,180 catalogue/coverage rows retained.
- 619,271 cohort candle rows and 1,808,234 cohort funding rows.
- Two zero-candle symbols and six quarantined OHLCV rows retained explicitly.
- All categories and quote/settlement denominations retained. The cohort is a current-catalogue survivor cohort, not a historically complete MEXC universe. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Frozen grid and sample

Formation windows: 1, 3, 5, 7, 14 and 30 observed daily intervals. Forward horizons: 1, 3, 5, 7, 14 and 30 observed daily intervals. Selection is made after completed close; entry is the next observed open; exit is the open after the specified number of subsequent observed intervals. No gaps are bridged or filled. At least 20 rankable contracts are required per date/window.

| Formation window | Eligible signal dates |
|---:|---:|
| 1 | 2,162 |
| 3 | 2,160 |
| 5 | 2,158 |
| 7 | 2,156 |
| 14 | 2,149 |
| 30 | 2,133 |

The paired sample count varies by forward horizon because some selected contracts do not have sufficient later observed bars.

## Full 36-cell results

Returns and intervals are percentages. Spread is top-gainer minus top-loser open-to-open return. The interval is a circular 30-date moving-block bootstrap 95% interval (5,000 replications; seed 20261216). The final column is the Holm-adjusted two-sided bootstrap sign probability across all 36 spread cells.

| Formation | Forward | Paired n | Gainer mean | Loser mean | Spread mean | Spread 95% interval | Holm p |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 2,162 | 0.53 | 0.45 | 0.08 | [-1.30, 1.36] | 1.000 |
| 1 | 3 | 2,162 | 1.95 | 1.39 | 0.55 | [-1.88, 2.96] | 1.000 |
| 1 | 5 | 2,161 | 3.97 | 2.76 | 1.21 | [-2.44, 4.75] | 1.000 |
| 1 | 7 | 2,159 | 5.26 | 3.34 | 1.92 | [-2.03, 6.19] | 1.000 |
| 1 | 14 | 2,152 | 6.99 | 9.62 | -2.64 | [-11.11, 3.66] | 1.000 |
| 1 | 30 | 2,136 | 13.80 | 14.69 | -0.89 | [-10.45, 8.83] | 1.000 |
| 3 | 1 | 2,160 | 1.33 | 0.28 | 1.05 | [-0.11, 2.21] | 1.000 |
| 3 | 3 | 2,160 | 3.88 | 0.45 | 3.43 | [0.81, 6.18] | 0.347 |
| 3 | 5 | 2,159 | 6.03 | 1.04 | 4.99 | [1.33, 8.87] | 0.211 |
| 3 | 7 | 2,157 | 6.58 | 1.73 | 4.85 | [0.73, 9.11] | 0.557 |
| 3 | 14 | 2,150 | 7.40 | 5.93 | 1.47 | [-3.97, 7.14] | 1.000 |
| 3 | 30 | 2,134 | 12.55 | 15.18 | -2.64 | [-15.16, 8.19] | 1.000 |
| 5 | 1 | 2,158 | 1.78 | 0.09 | 1.69 | [0.69, 2.69] | 0.058 |
| 5 | 3 | 2,158 | 3.45 | 0.26 | 3.19 | [0.32, 6.01] | 0.724 |
| 5 | 5 | 2,157 | 4.88 | 0.21 | 4.67 | [0.54, 8.88] | 0.706 |
| 5 | 7 | 2,155 | 4.90 | 0.14 | 4.75 | [0.05, 9.68] | 1.000 |
| 5 | 14 | 2,148 | 5.55 | 3.82 | 1.74 | [-4.63, 8.50] | 1.000 |
| 5 | 30 | 2,132 | 12.61 | 9.67 | 2.95 | [-8.45, 14.61] | 1.000 |
| 7 | 1 | 2,156 | 1.70 | 0.22 | 1.49 | [0.47, 2.50] | 0.182 |
| 7 | 3 | 2,156 | 3.06 | 0.24 | 2.82 | [0.08, 5.59] | 1.000 |
| 7 | 5 | 2,155 | 4.67 | 0.16 | 4.51 | [0.44, 8.75] | 0.724 |
| 7 | 7 | 2,153 | 5.03 | 0.62 | 4.42 | [-0.62, 9.80] | 1.000 |
| 7 | 14 | 2,146 | 5.78 | 4.15 | 1.64 | [-5.25, 9.05] | 1.000 |
| 7 | 30 | 2,130 | 12.28 | 9.12 | 3.15 | [-9.45, 16.16] | 1.000 |
| 14 | 1 | 2,149 | 0.25 | 0.37 | -0.12 | [-1.30, 1.00] | 1.000 |
| 14 | 3 | 2,149 | 1.05 | 0.59 | 0.45 | [-2.27, 2.94] | 1.000 |
| 14 | 5 | 2,148 | 2.27 | 0.91 | 1.37 | [-2.83, 5.24] | 1.000 |
| 14 | 7 | 2,146 | 3.79 | 1.48 | 2.31 | [-3.17, 7.54] | 1.000 |
| 14 | 14 | 2,139 | 7.38 | 2.53 | 4.85 | [-2.79, 12.61] | 1.000 |
| 14 | 30 | 2,123 | 14.18 | 9.98 | 4.19 | [-11.42, 19.59] | 1.000 |
| 30 | 1 | 2,133 | 1.05 | 0.38 | 0.67 | [-0.20, 1.53] | 1.000 |
| 30 | 3 | 2,133 | 3.46 | 1.39 | 2.06 | [-0.49, 4.79] | 1.000 |
| 30 | 5 | 2,132 | 5.98 | 1.23 | 4.75 | [0.67, 9.18] | 0.480 |
| 30 | 7 | 2,130 | 8.58 | 1.57 | 7.01 | [1.66, 12.77] | 0.204 |
| 30 | 14 | 2,123 | 13.09 | 1.48 | 11.61 | [1.28, 23.74] | 0.724 |
| 30 | 30 | 2,107 | 25.05 | -1.24 | 26.29 | [7.10, 50.54] | 0.282 |

## Preliminary interpretation

No one of the 36 spread cells passes the 5% family-wise Holm threshold. The closest is a 5-interval formation window with a 1-interval forward horizon: mean spread +1.69%, 95% block interval [+0.69%, +2.69%], Holm-adjusted probability 0.0576. It is not a pass.

The 30×30 cell has a large +26.29% mean spread, but the median gainer, loser and spread returns are all negative (−14.86%, −9.28% and −2.98%, respectively). The mean is therefore strongly influenced by extreme right-tail observations; its adjusted probability is 0.2816. This is not a robust result.

The 1-day formation compatibility control reproduces the earlier daily-extreme study at reported precision, including 2,162 signal dates and the same 30-interval-purged split counts (development 1,063; validation 304; later exploratory 640). This is a compatibility check, not independent confirmation.

## Interpretation limits

This is gross historical OHLCV measurement. It does not model historical spreads, depth, market impact, funding, fees, fills, contract mechanics or capital constraints. The later exploratory window is not untouched. The result is not causal evidence, a forward paper simulation, or validated/promotable trading alpha.

Full durable event/coverage ledgers, executable repository code and Actions validation are still required before issue #141 can be closed.
