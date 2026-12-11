# Results — MEXC crypto perpetual weekend risk premium

**Disposition: TEST_COMPLETED_REJECT.** The preregistered positive weekend-volatility-premium hypothesis is rejected for the tested fixed current-catalogue crypto cross-margin cohort.

## Data and coverage

- Pinned artifact SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; verified locally before analysis.
- Catalogue records: 1,180.
- Exact active cross-margin predicate: 1,167.
- Canonical classifier crypto cohort: 401 contracts; 401 matching candle files.
- Valid consecutive daily return observations: 399,734 across 2,167 UTC dates.
- Complete weekly comparisons: 309 total; 156 development and 153 OOS.
- A weekly observation requires both weekend dates and at least four weekday dates. Symbol returns require adjacent 86,400-second bars; missing dates are never bridged.

## Frozen OOS result (2024-01-01 to 2026-12-07)

| Metric | Result |
|---|---:|
| Weekend mean cross-sectional absolute return | 0.037843 |
| Weekday mean cross-sectional absolute return | 0.044129 |
| Weekend minus weekday | -0.006286 |
| Weekend / weekday ratio | 0.8576 |
| 95% circular 4-week block interval for difference | [-0.008954, -0.003522] |
| OOS complete weeks | 153 |

The 95% interval lies wholly below zero. The result is opposite the hypothesized positive weekend premium: weekend absolute returns were approximately 14.2% lower than weekday absolute returns on the ratio-of-means basis.

Development (156 weeks) also showed a negative weekend-minus-weekday difference (-0.011265).

### OOS calendar-year stability

| Year | Complete weeks | Weekend minus weekday | Ratio |
|---|---:|---:|---:|
| 2024 | 53 | -0.007684 | 0.8301 |
| 2025 | 52 | -0.006744 | 0.8548 |
| 2026 through Dec 7 | 48 | -0.004246 | 0.8949 |

All three OOS years have the same negative sign. The weekend lull attenuates over time, but remains present in each year.

## Independent reproduction

A second implementation using Python's standard-library CSV/gzip parsing and explicit per-symbol previous-timestamp checks independently reproduced:
- 401 selected symbols;
- 2,167 dates;
- 153 OOS complete weeks;
- OOS mean difference -0.006285957734356129;
- identical 95% interval to numerical precision.

## Interpretation and limitations

This is a descriptive calendar-regime replication, not a forecast model, causal result, portfolio strategy or trading alpha. The broad published literature already documents weekend calendar effects and lower weekend activity; the incremental contribution here is a MEXC-specific replication across the available classified crypto perpetual cohort, not a novel anomaly claim. The fixed cohort is selected from a current catalogue and is subject to survivorship/left-censoring. The archive's catalogue exhaustiveness and historical listing/delisting completeness are not established. Equal-weighted cross-sectional averages do not represent investable portfolio returns and ignore costs, depth, spread, funding, margin and execution constraints.

**Conclusion:** reject the positive weekend-volatility-premium hypothesis for this cohort and sample. Do not tune, reverse or reopen this specification. No validated/promotable trading alpha is established. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

The repository's previously published category summary for this same 1,180-record archive reports 776 crypto and 162 equity members, whereas the fetched `research/mexc_data_completion.py` canonical `classify_mexc_category` function, applied literally to the archive, yields 401 crypto and 552 equity members among the 1,167 active cross-margin contracts (plus 22 commodity, 7 FX and 185 unclassified). This classification-parity discrepancy is unresolved. The result is therefore strictly limited to the 401-symbol cohort produced by that exact function; it must not be generalized to the README's reported 776-contract crypto cohort. The successor task must reconcile the category classifier provenance and counts before relying on cross-category comparisons.

