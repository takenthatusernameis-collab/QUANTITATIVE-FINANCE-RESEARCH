# Results — rolling drawdown depth → forward realized variance

**Disposition: TEST_COMPLETED_REJECT.** Exploratory forecast diagnostic only; not trading alpha.

## Data and cohort
- Acquisition run 48133793141 / artifact 16212166674.
- ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; ZIP CRC passed.
- Raw perpetual catalogue: 1,180; exact active cross-margin predicate: 1,167. All eligible contracts had raw candle members.
- All categories and quote denominations retained at membership. The 160 scored OOS symbols were 131 crypto, 28 unclassified and 1 commodity; equity/FX did not meet the per-symbol training-history threshold.
- 577,319 valid feature/target rows; 104,881 development rows; 160 symbols met the 100-row training minimum.
- OOS: 170,196 scored observations across 1,068 dates, 2024-01-01 through 2026-12-03.
- Train dates: 2021-01-29 through 2023-12-26. Only consecutive daily observations used; source-quarantined rows removed; gaps not bridged.

## Results
| Metric | Baseline | Drawdown-augmented |
|---|---:|---:|
| Date-first mean OOS QLIKE | 0.6707189020 | 0.6945483476 |

- Augmented-minus-baseline QLIKE: **+0.0238294456** (3.5528% worse).
- 95% circular seven-date block interval: **[+0.0125507513, +0.0366323838]**.
- 5,000 replications; seed 20261212.
- Median per-symbol training coefficient on DD20: +0.430863; 78.75% of fitted coefficients positive, consistent with the directional sign but not enough to overcome worse OOS forecasts.
- Median OOS DD20: −0.13577.

## OOS readiness
- Crypto: 131 symbols / 139,375 rows.
- Unclassified: 28 / 29,769.
- Commodity: 1 / 1,052.
- Equity and FX: zero scored symbols under the frozen per-symbol 100-training-row rule; they remain in catalogue membership.
- Quote: USDT 158 symbols / 168,061 rows; USD 2 / 2,135 rows. No cross-quote NAV or portfolio aggregation is performed.

## Interpretation
The drawdown feature worsened OOS QLIKE and the block interval is wholly positive. Reject this frozen specification. Do not tune the lookback, threshold, model or sample to rescue it. The result does not imply drawdown is useless for portfolio risk management; it rejects this incremental five-session variance-forecasting test on this cohort.

## Limitations
In-session exploratory freeze, not independently preregistered. Current-active survivor cohort and uneven category readiness. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No trading strategy, execution costs or realized portfolio alpha was tested.
