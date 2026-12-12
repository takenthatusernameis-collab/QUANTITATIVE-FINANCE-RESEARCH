# Results — daily close-location × relative-volume pressure → next-day return

**Disposition: TEST_COMPLETED_REJECT.** Exploratory one-day return-forecast diagnostic only; not trading alpha or causal evidence.

## Frozen design and source
The pre-outcome specification was committed at `b35b205fb0f03131b4aaba567c9fdc3bf1b5725f` before calculation. The selected signal was `CLV × log(relative volume)`, where CLV=(2C−H−L)/(H−L), zero for a zero-range bar, and relative volume compares today's volume with the median of the prior 20 observations. The baseline was per-instrument OLS with intercept, prior five-session return and log trailing-20-session variance; the augmented model added the pressure signal. Training targets ended by 2023-12-31; OOS targets were 2024-01-08 through 2026-12-03. No funding data were used.

- MEXC run 48133793141; artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Raw catalogue: 1,180; exact active cross-margin predicate: 1,167.
- All categories and quote denominations retained in membership; no cross-quote aggregation.
- Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Results
| Metric | Baseline | Augmented |
|---|---:|---:|
| Date-first OOS MSE | 0.00277581818670 | 0.00278388475154 |

- Augmented-minus-baseline MSE: **+0.00000806656484**, or **+0.29060% worse**.
- 95% circular seven-date block interval: **[+0.00000576238800, +0.00001049637467]**.
- 5,000 replications; seed 20261212.
- Median daily cross-sectional rank IC of pressure vs next-day return: +0.000170.
- Positive daily rank IC fraction: 50.14%.

The block interval is wholly above zero: the frozen augmented forecast is worse on the primary OOS metric. The candidate is rejected; no tuning or rescue variants were run.

## Coverage
- 587,808 valid signal/target rows across the eligible catalogue before model-specific fitting.
- 160 instruments met the frozen 100-training-observation threshold and had OOS predictions.
- 169,760 OOS predictions over 1,061 dates.
- OOS model-ready instruments: crypto 131, unclassified 28, commodity 1; equity and FX did not meet the per-instrument training threshold.
- OOS quote representation: USDT 158 instruments, USD 2. This is a readiness result, not a change to the full 1,167-instrument membership ledger.

## Independent reproduction
A second implementation using Python standard-library CSV/gzip parsing and NumPy (not pandas or the primary panel-construction path) reproduced the row counts, model-ready symbols, OOS predictions, date count, both MSEs, delta, block interval, median rank IC and positive-IC fraction to floating-point precision.

## Limitations
This is an exploratory forecasting test on a current-active survivor cohort. The archive/OOS window have prior research exposure; the pre-outcome freeze is timestamped in Git but is not an external trusted timestamp. Daily OHLCV CLV is only a coarse close-location proxy, not signed trades or order flow. The forecast metric does not establish a profitable strategy, execution feasibility, causality or validated/promotable trading alpha. No validated/promotable trading alpha is established.
