# Results — weekend calendar indicator → next-day realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE (exploratory forecast-only).**

## Source and universe
- Exact archive SHA-256 verified: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Observed catalogue: 1,180 perpetuals; exact active cross-margin predicate: 1,167.
- All categories remained in membership accounting. Model-ready cohort: 241 symbols, all raw typeLabel 0. This is a readiness limitation, not a category filter.
- 592,922 strict adjacent-day target/predictor rows before training-readiness restriction.
- Training: 187,637 rows. OOS: 170,146 rows across 706 dates.
- No missing calendar intervals were bridged.

## Frozen-as-executed model
Pooled within-symbol fixed-effect OLS of log next-day squared return on log trailing RV1/RV5/RV22. Augmented model adds a Saturday/Sunday target-date indicator. Train before 2025-01-01; OOS from 2025-01-01. Date-first QLIKE; 5,000 circular seven-date bootstrap draws.

## Primary OOS results
| Metric | Baseline HAR | HAR + weekend |
|---|---:|---:|
| Date-first QLIKE | 4.5088910418 | 4.5047575134 |

- Augmented-minus-baseline loss: **−0.0041335285** (0.0917% improvement).
- 95% circular seven-date interval: **[−0.18041714, +0.18495387]**, crosses zero.
- Weekend coefficient: **−0.57048795** in the log-target model.
- Training/OOS symbols: 241; OOS dates: 706.

## Independent reproduction
A materially separate standard-library CSV/gzip parser and NumPy implementation rebuilt the exact catalogue predicate, strict adjacent-day returns, per-symbol training means, within-symbol fixed-effect regressions, OOS forecasts and date-first QLIKE. It reproduced 241 symbols, 187,637 training rows, 170,146 OOS rows, 706 dates, both mean QLIKE values and the loss difference to displayed precision. The independent implementation did not independently recompute the bootstrap interval; that interval is from the primary implementation.

## Interpretation and limitations
The point estimate is a very small improvement and uncertainty is wide and crosses zero. The weekend coefficient is negative, but this alone is not evidence of stable or economically useful forecast value. Model-ready observations came exclusively from raw typeLabel 0, so no all-category predictive claim is supported. This is forecast-only, not a portfolio backtest, causal result or trading alpha.

**Process deviation:** no committed pre-outcome freeze existed before the first metric calculation. The freeze file was written after observing results. This experiment is exploratory, not confirmatory. Do not retune, redefine weekend or promote the result. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**; no validated/promotable trading alpha is established.
