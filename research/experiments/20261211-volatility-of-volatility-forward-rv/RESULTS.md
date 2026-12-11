# Results — volatility-of-volatility → five-session forward realized variance

**Disposition: TEST_COMPLETED_REJECT** for the incremental predictive hypothesis on the pinned current-catalogue active cross-margin perpetual cohort. This is a forecast diagnostic, not trading alpha or causal evidence.

## Frozen design

- Source: MEXC Actions run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Catalogue: 1,180 records; exact Trend Quality eligibility predicate selects 1,167.
- No category, quote or settlement filter.
- Daily log close-to-close returns; only consecutive 86,400-second bars are used. Missing dates are never bridged.
- At decision date t, baseline feature is mean squared return over the preceding 20 consecutive daily intervals.
- Added feature is the sample standard deviation of log realized variance across four non-overlapping five-return blocks inside those same 20 prior intervals (volatility-of-volatility).
- Target is the sum of squared returns over the next five consecutive daily intervals.
- Per-symbol OLS models predict log target from log RV20 (baseline) and from log RV20 plus volatility-of-volatility (augmented); models are fit on training observations only.
- Training decision dates through 2023-12-26; OOS 2024-01-01 through 2026-12-03. No OOS fitting.
- Primary metric: date-first mean QLIKE, `log(forecast)+target/forecast`; forecasts are exponentiated fitted log-targets and bounded only to avoid numerical overflow.
- Uncertainty: circular seven-date moving-block bootstrap, 5,000 replications, seed 20261211.

## Sample

- 589,577 valid symbol-date feature/target observations generated before model readiness.
- 160 instruments met at least 100 training observations and 20 OOS observations.
- 170,880 paired OOS symbol-date observations across 1,068 dates.
- The eligibility predicate and cohort are product-level; category labels were not used in feature construction or selection.

## OOS result

| Metric | Baseline RV20 | RV20 + VoV20 |
|---|---:|---:|
| Date-first mean QLIKE | -3.082284 | -3.064376 |

- Augmented-minus-baseline QLIKE: **+0.0179075** (worse).
- Relative deterioration versus absolute baseline QLIKE: approximately 0.581%.
- Circular seven-date bootstrap 95% interval: **[-0.000531, +0.035347]**.

The point estimate favors the baseline; the interval includes zero. The preregistered advance condition (positive OOS QLIKE improvement with interval wholly below zero) is not met. Because the augmented model is worse at the point estimate and no robust improvement is established, the incremental volatility-of-volatility predictor is rejected for this frozen specification and cohort.

## Limitations

This analysis was specified and executed within one session and is exploratory/non-confirmatory. It uses a current-catalogue survivor cohort, not a historically complete MEXC universe. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. The forecast target is daily squared-return variance proxy, not intraday realized variance. OOS targets overlap across adjacent decision dates; the moving-block interval addresses serial dependence approximately but does not cure survivor bias or in-session design selection. No portfolio returns, costs, or trading alpha were tested.

Do not tune feature definitions, change block lengths, or reopen this specification. No validated/promotable trading alpha is established.
