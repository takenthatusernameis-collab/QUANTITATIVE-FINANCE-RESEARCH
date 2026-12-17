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

## Selection coverage and concentration

| Formation | Side | Events | Unique symbols | Top-1 symbol (share) | Top-10 event share | Category counts | typeLabel counts | quoteCoin counts | settleCoin counts |
|---:|---|---:|---:|---|---:|---|---|---|---|
| 1 | gainer | 2,162 | 449 | TURBO_USDT (1.43%) | 10.64% | {"commodity": 8, "crypto": 1624, "unclassified": 530} | {"2": 3, "UNKNOWN": 2159} | {"USD": 5, "USDC": 1, "USDT": 2156} | {"ADA": 1, "BTC": 1, "ETH": 3, "USDC": 1, "USDT": 2156} |
| 1 | loser | 2,162 | 436 | PEOPLE_USDT (1.90%) | 12.90% | {"commodity": 3, "crypto": 1609, "unclassified": 550} | {"2": 9, "UNKNOWN": 2153} | {"USDC": 1, "USDT": 2161} | {"USDC": 1, "USDT": 2161} |
| 3 | gainer | 2,160 | 394 | AXS_USDT (1.39%) | 11.81% | {"commodity": 7, "crypto": 1674, "unclassified": 479} | {"UNKNOWN": 2160} | {"USD": 6, "USDC": 1, "USDT": 2153} | {"ADA": 3, "BTC": 2, "ETH": 1, "USDC": 1, "USDT": 2153} |
| 3 | loser | 2,160 | 401 | TURBO_USDT (1.85%) | 13.80% | {"commodity": 4, "crypto": 1581, "unclassified": 575} | {"2": 7, "UNKNOWN": 2153} | {"USDC": 1, "USDT": 2159} | {"USDC": 1, "USDT": 2159} |
| 5 | gainer | 2,158 | 357 | PEOPLE_USDT (1.81%) | 12.93% | {"commodity": 6, "crypto": 1665, "unclassified": 487} | {"UNKNOWN": 2158} | {"USD": 3, "USDT": 2155} | {"ADA": 2, "BTC": 1, "USDT": 2155} |
| 5 | loser | 2,158 | 374 | JASMY_USDT (2.22%) | 13.81% | {"commodity": 4, "crypto": 1614, "unclassified": 540} | {"2": 2, "UNKNOWN": 2156} | {"USD": 1, "USD1": 1, "USDC": 1, "USDT": 2155} | {"ETH": 1, "USD1": 1, "USDC": 1, "USDT": 2155} |
| 7 | gainer | 2,156 | 326 | PEOPLE_USDT (1.90%) | 13.68% | {"commodity": 6, "crypto": 1670, "unclassified": 480} | {"UNKNOWN": 2156} | {"USD": 5, "USDT": 2151} | {"ADA": 1, "BTC": 3, "ETH": 1, "USDT": 2151} |
| 7 | loser | 2,156 | 347 | JASMY_USDT (2.41%) | 14.84% | {"commodity": 5, "crypto": 1623, "unclassified": 528} | {"UNKNOWN": 2156} | {"USD1": 1, "USDT": 2155} | {"USD1": 1, "USDT": 2155} |
| 14 | gainer | 2,149 | 265 | CHZ_USDT (1.86%) | 16.24% | {"commodity": 5, "crypto": 1669, "unclassified": 475} | {"UNKNOWN": 2149} | {"USD": 2, "USDT": 2147} | {"BTC": 2, "USDT": 2147} |
| 14 | loser | 2,149 | 303 | JASMY_USDT (2.75%) | 16.80% | {"commodity": 6, "crypto": 1623, "unclassified": 520} | {"UNKNOWN": 2149} | {"USD": 1, "USDC": 1, "USDT": 2147} | {"ETH": 1, "USDC": 1, "USDT": 2147} |
| 30 | gainer | 2,133 | 174 | 1000BONK_USDT (2.63%) | 21.05% | {"crypto": 1799, "unclassified": 334} | {"UNKNOWN": 2133} | {"USDT": 2133} | {"USDT": 2133} |
| 30 | loser | 2,133 | 238 | JASMY_USDT (3.09%) | 20.63% | {"commodity": 6, "crypto": 1649, "unclassified": 478} | {"UNKNOWN": 2133} | {"USDT": 2133} | {"USDT": 2133} |

## Distribution tails

| Formation | Horizon | Gainer q05/q95 | Loser q05/q95 | Spread q01/q99 | Spread lower/upper 5% mean | Positive spread fraction |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | -25.32%/35.74% | -19.31%/24.78% | -79.98%/95.62% | -67.00%/75.52% | 46.39% |
| 1 | 3 | -36.31%/55.52% | -29.62%/39.60% | -108.97%/137.10% | -107.32%/124.82% | 48.10% |
| 1 | 5 | -42.47%/73.92% | -36.61%/54.46% | -155.72%/245.03% | -149.51%/178.71% | 47.39% |
| 1 | 7 | -47.19%/88.90% | -42.33%/69.70% | -184.63%/228.07% | -164.03%/212.72% | 46.83% |
| 1 | 14 | -55.12%/116.34% | -52.47%/96.00% | -317.28%/373.26% | -305.53%/272.78% | 48.19% |
| 1 | 30 | -66.38%/171.14% | -65.56%/166.56% | -518.25%/528.07% | -417.62%/418.25% | 47.33% |
| 3 | 1 | -25.27%/37.57% | -18.35%/23.56% | -67.00%/101.39% | -61.32%/78.55% | 46.44% |
| 3 | 3 | -36.72%/70.29% | -29.00%/35.85% | -108.78%/168.99% | -88.08%/145.65% | 47.27% |
| 3 | 5 | -46.14%/90.41% | -36.69%/46.05% | -165.66%/243.33% | -124.89%/190.39% | 49.00% |
| 3 | 7 | -49.38%/99.55% | -42.34%/58.90% | -178.39%/249.50% | -153.46%/221.46% | 47.43% |
| 3 | 14 | -59.80%/117.40% | -52.69%/85.12% | -312.89%/356.34% | -247.89%/272.39% | 48.98% |
| 3 | 30 | -68.43%/173.13% | -64.92%/155.76% | -505.48%/561.27% | -444.34%/421.01% | 46.86% |
| 5 | 1 | -22.95%/37.94% | -18.35%/19.38% | -68.07%/90.29% | -56.83%/76.57% | 47.68% |
| 5 | 3 | -37.11%/67.63% | -28.43%/32.68% | -111.69%/142.57% | -93.01%/134.12% | 46.48% |
| 5 | 5 | -45.64%/82.22% | -37.57%/42.64% | -143.93%/185.76% | -116.70%/178.61% | 47.75% |
| 5 | 7 | -50.46%/92.26% | -44.52%/53.47% | -166.98%/220.30% | -131.18%/202.80% | 47.75% |
| 5 | 14 | -60.42%/113.86% | -52.59%/80.21% | -282.73%/353.54% | -216.83%/251.44% | 46.42% |
| 5 | 30 | -70.38%/185.09% | -65.23%/124.14% | -501.97%/607.12% | -369.28%/434.19% | 45.92% |
| 7 | 1 | -22.49%/36.02% | -17.63%/18.38% | -69.64%/83.33% | -57.83%/70.88% | 48.70% |
| 7 | 3 | -36.31%/63.87% | -28.96%/30.45% | -115.64%/141.04% | -94.11%/128.66% | 48.14% |
| 7 | 5 | -45.73%/84.07% | -37.38%/39.65% | -158.76%/180.34% | -121.08%/173.94% | 48.07% |
| 7 | 7 | -51.08%/91.19% | -43.10%/57.82% | -180.51%/212.72% | -132.25%/201.93% | 47.10% |
| 7 | 14 | -59.85%/125.31% | -50.30%/86.59% | -298.32%/320.27% | -221.50%/243.19% | 48.42% |
| 7 | 30 | -71.46%/194.80% | -62.81%/143.29% | -498.50%/615.62% | -346.91%/412.67% | 46.43% |
| 14 | 1 | -23.56%/30.33% | -14.94%/16.20% | -68.70%/69.12% | -59.45%/56.73% | 45.79% |
| 14 | 3 | -36.30%/53.85% | -25.48%/29.06% | -101.64%/121.99% | -94.89%/99.43% | 47.37% |
| 14 | 5 | -45.93%/74.65% | -32.88%/43.04% | -143.54%/147.17% | -120.15%/134.09% | 49.49% |
| 14 | 7 | -50.40%/87.02% | -37.01%/49.45% | -179.71%/183.48% | -143.85%/169.42% | 47.62% |
| 14 | 14 | -61.52%/132.25% | -47.43%/70.03% | -259.90%/332.69% | -199.97%/242.78% | 47.45% |
| 14 | 30 | -73.72%/207.45% | -58.14%/113.41% | -514.24%/573.54% | -393.38%/400.10% | 47.06% |
| 30 | 1 | -19.11%/28.74% | -13.08%/15.13% | -51.85%/58.27% | -43.85%/49.40% | 48.10% |
| 30 | 3 | -31.17%/54.25% | -23.22%/28.85% | -85.03%/120.27% | -84.56%/104.32% | 49.84% |
| 30 | 5 | -39.78%/74.25% | -29.07%/37.81% | -94.59%/189.88% | -93.19%/157.74% | 48.97% |
| 30 | 7 | -45.42%/88.53% | -33.29%/43.24% | -116.81%/224.70% | -111.73%/214.76% | 48.26% |
| 30 | 14 | -60.33%/131.95% | -43.10%/58.67% | -171.01%/347.89% | -128.63%/298.08% | 46.73% |
| 30 | 30 | -70.39%/258.48% | -52.98%/80.93% | -173.36%/711.86% | -143.33%/527.49% | 47.18% |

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
| `COVERAGE_LEDGER.csv.gz` | 1,180 | 105,307 | `35266f0fd4ece80dc7a5fbf35d4d28707f09bea5cd93d4ffdc34ffaf8204f4cc` |
| `DATE_WINDOW_COVERAGE.csv.gz` | 12,918 | 3,308,547 | `7d9008b1e937a666511b0d0bbee6052da7664989be7494cec089f7bb8c244a26` |
| `SUMMARY_36_CELLS.csv.gz` | 36 | 10,931 | `624ea068b9938381c614e83b915b9f5815b21a58b72b53b3d84ff05fcd475eed` |
