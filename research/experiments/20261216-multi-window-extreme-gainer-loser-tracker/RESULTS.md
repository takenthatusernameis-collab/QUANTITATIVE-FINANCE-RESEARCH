# Multi-window extreme gainer/loser forward-performance tracker

**Disposition: TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**  
**Claim class:** descriptive forward-performance/event study; not predictive alpha or a trading strategy.  
**Pinned source SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Coverage and design

- 1180 catalogue/coverage records; 1167 active cross-margin research contracts.
- 620,033 candle rows and 1,812,557 funding rows verified; cohort contains 619,271 candle rows and 1,808,234 funding rows.
- 1180 candle-member and funding-member hashes verified; 6 quarantined OHLCV rows retained; zero-candle symbols: BSTOCK_USDT, MODSTOCK_USDT.
- 12,918 date/window selections across formation windows 1, 3, 5, 7, 14, 30; forward horizons 1, 3, 5, 7, 14, 30.
- Signal is ranked after the completed daily close; entry is the next observed open; exit is the open after H subsequent observed intervals. No missing observations are filled or bridged.
- 95% circular moving-block intervals use 30-date blocks, 5,000 replications and one deterministic RNG stream across the 36-cell family; Holm correction covers all 36 spread comparisons.

## Full 36-cell results

Returns and intervals are percentages. Paired n counts dates where both selected sides have valid forward outcomes.

| Formation | Forward | Paired n | Gainer mean | Loser mean | Spread mean | Spread median | Spread 95% interval | Holm p |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 2,162 | 0.53% | 0.45% | 0.08% | -1.21% | [-1.31%, 1.33%] | 1.0000 |
| 1 | 3 | 2,162 | 1.95% | 1.39% | 0.55% | -0.85% | [-1.98%, 3.15%] | 1.0000 |
| 1 | 5 | 2,161 | 3.97% | 2.76% | 1.21% | -1.54% | [-2.39%, 5.00%] | 1.0000 |
| 1 | 7 | 2,159 | 5.26% | 3.34% | 1.92% | -1.66% | [-2.23%, 6.21%] | 1.0000 |
| 1 | 14 | 2,152 | 6.99% | 9.62% | -2.64% | -1.42% | [-11.03%, 3.70%] | 1.0000 |
| 1 | 30 | 2,136 | 13.80% | 14.69% | -0.89% | -2.29% | [-10.38%, 8.53%] | 1.0000 |
| 3 | 1 | 2,160 | 1.33% | 0.28% | 1.05% | -0.95% | [-0.13%, 2.25%] | 1.0000 |
| 3 | 3 | 2,160 | 3.88% | 0.45% | 3.43% | -1.24% | [0.68%, 6.34%] | 0.4560 |
| 3 | 5 | 2,159 | 6.03% | 1.04% | 4.99% | -0.72% | [1.35%, 8.82%] | 0.2244 |
| 3 | 7 | 2,157 | 6.58% | 1.73% | 4.85% | -1.80% | [0.71%, 9.33%] | 0.4756 |
| 3 | 14 | 2,150 | 7.40% | 5.93% | 1.47% | -1.34% | [-3.93%, 7.07%] | 1.0000 |
| 3 | 30 | 2,134 | 12.55% | 15.18% | -2.64% | -3.10% | [-15.17%, 8.60%] | 1.0000 |
| 5 | 1 | 2,158 | 1.78% | 0.09% | 1.69% | -0.73% | [0.68%, 2.73%] | 0.0840 |
| 5 | 3 | 2,158 | 3.45% | 0.26% | 3.19% | -1.29% | [0.25%, 6.14%] | 0.8424 |
| 5 | 5 | 2,157 | 4.88% | 0.21% | 4.67% | -1.51% | [0.59%, 8.76%] | 0.7128 |
| 5 | 7 | 2,155 | 4.90% | 0.14% | 4.75% | -1.54% | [0.05%, 9.78%] | 1.0000 |
| 5 | 14 | 2,148 | 5.55% | 3.82% | 1.74% | -3.17% | [-5.06%, 8.41%] | 1.0000 |
| 5 | 30 | 2,132 | 12.61% | 9.67% | 2.95% | -4.04% | [-8.45%, 14.48%] | 1.0000 |
| 7 | 1 | 2,156 | 1.70% | 0.22% | 1.49% | -0.36% | [0.46%, 2.51%] | 0.1768 |
| 7 | 3 | 2,156 | 3.06% | 0.24% | 2.82% | -0.70% | [0.00%, 5.63%] | 1.0000 |
| 7 | 5 | 2,155 | 4.67% | 0.16% | 4.51% | -1.19% | [0.41%, 8.87%] | 0.8424 |
| 7 | 7 | 2,153 | 5.03% | 0.62% | 4.42% | -1.57% | [-0.56%, 9.73%] | 1.0000 |
| 7 | 14 | 2,146 | 5.78% | 4.15% | 1.64% | -1.48% | [-5.69%, 9.07%] | 1.0000 |
| 7 | 30 | 2,130 | 12.28% | 9.12% | 3.15% | -3.50% | [-9.41%, 16.34%] | 1.0000 |
| 14 | 1 | 2,149 | 0.25% | 0.37% | -0.12% | -0.88% | [-1.31%, 0.98%] | 1.0000 |
| 14 | 3 | 2,149 | 1.05% | 0.59% | 0.45% | -1.20% | [-2.38%, 3.05%] | 1.0000 |
| 14 | 5 | 2,148 | 2.27% | 0.91% | 1.37% | -0.34% | [-2.88%, 5.46%] | 1.0000 |
| 14 | 7 | 2,146 | 3.79% | 1.48% | 2.31% | -1.28% | [-3.27%, 8.03%] | 1.0000 |
| 14 | 14 | 2,139 | 7.38% | 2.53% | 4.85% | -2.24% | [-3.06%, 12.74%] | 1.0000 |
| 14 | 30 | 2,123 | 14.18% | 9.98% | 4.19% | -2.75% | [-11.98%, 19.47%] | 1.0000 |
| 30 | 1 | 2,133 | 1.05% | 0.38% | 0.67% | -0.52% | [-0.22%, 1.56%] | 1.0000 |
| 30 | 3 | 2,133 | 3.46% | 1.39% | 2.06% | -0.14% | [-0.57%, 4.82%] | 1.0000 |
| 30 | 5 | 2,132 | 5.98% | 1.23% | 4.75% | -0.36% | [0.80%, 9.23%] | 0.4464 |
| 30 | 7 | 2,130 | 8.58% | 1.57% | 7.01% | -1.21% | [1.64%, 12.78%] | 0.2560 |
| 30 | 14 | 2,123 | 13.09% | 1.48% | 11.61% | -2.45% | [1.65%, 23.21%] | 0.5600 |
| 30 | 30 | 2,107 | 25.05% | -1.24% | 26.29% | -2.98% | [6.68%, 50.05%] | 0.0720 |

## Interpretation

The smallest Holm-adjusted spread probability is 0.0720 (formation 30, forward 30); **no cell passes the 5% family-wise threshold**.
The large long-horizon mean spreads are right-skewed; the median can be negative. Later exploratory dates are not an untouched holdout. OHLCV does not establish historical spreads, depth, fills, market impact, funding costs, fee schedules or executable capacity.

## Chronological sample counts

| Formation | Split | Before 30-interval purge | After purge |
|---:|---|---:|---:|
| 1 | development | 1,065 | 1,034 |
| 1 | validation | 307 | 276 |
| 1 | later_exploratory_not_untouched | 672 | 641 |
| 3 | development | 1,063 | 1,032 |
| 3 | validation | 307 | 276 |
| 3 | later_exploratory_not_untouched | 672 | 641 |
| 5 | development | 1,061 | 1,030 |
| 5 | validation | 307 | 276 |
| 5 | later_exploratory_not_untouched | 672 | 641 |
| 7 | development | 1,059 | 1,028 |
| 7 | validation | 307 | 276 |
| 7 | later_exploratory_not_untouched | 672 | 641 |
| 14 | development | 1,052 | 1,021 |
| 14 | validation | 307 | 276 |
| 14 | later_exploratory_not_untouched | 672 | 641 |
| 30 | development | 1,036 | 1,005 |
| 30 | validation | 307 | 276 |
| 30 | later_exploratory_not_untouched | 672 | 641 |

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Durable compressed ledgers

Full event, source-coverage, date/window-coverage and 36-cell summary ledgers are retained as deterministic gzip CSV files. The uncompressed build intermediates were verified and removed after independent reproduction.

| File | Rows | Compressed bytes | SHA-256 |
|---|---:|---:|---|
| `EVENT_LEDGER_L01.csv.gz` | 2,162 | 1,138,999 | `beb68e5a6d472d14122b99ed6b6090c01350fb56fcf204d4a5fd43e45b2c5c73` |
| `EVENT_LEDGER_L03.csv.gz` | 2,160 | 1,135,795 | `54fc556f1a9e06de2b1d0459e16b8715664139d13959cf2084928ee72cce664b` |
| `EVENT_LEDGER_L05.csv.gz` | 2,158 | 1,133,891 | `00c0ee2314101dfc84da24716a8a7a40fe47e2007534a6a2332f7618c9c10ce3` |
| `EVENT_LEDGER_L07.csv.gz` | 2,156 | 1,130,728 | `c8b8ae777577dffd518068b980004d4cb0bbfd18a968bb09d6e99ae63e0bec09` |
| `EVENT_LEDGER_L14.csv.gz` | 2,149 | 1,124,376 | `d8e1433c0e6868aea3afaa046b76053be79c6d31b39009c8850c3adb4f6aea87` |
| `EVENT_LEDGER_L30.csv.gz` | 2,133 | 1,116,099 | `071e1408ec14141cfd26e4c74d0a1c4828ffbf4479cf2181f7fab9cd116d9a2e` |
| `COVERAGE_LEDGER.csv.gz` | 1,180 | 104,969 | `9c8eff138ef3b701f81a74f37914376427a7d85ee309347906d70358c80ce1c9` |
| `DATE_WINDOW_COVERAGE.csv.gz` | 12,918 | 3,308,547 | `7d9008b1e937a666511b0d0bbee6052da7664989be7494cec089f7bb8c244a26` |
| `SUMMARY_36_CELLS.csv.gz` | 36 | 4,308 | `ee0719984c35db164468ce7a3fe3a39b2ac28434f017b42ceac0179ca2192cc4` |
