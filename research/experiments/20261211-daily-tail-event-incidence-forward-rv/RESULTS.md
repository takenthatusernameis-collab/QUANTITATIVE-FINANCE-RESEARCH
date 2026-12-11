# Results — daily tail-event incidence → five-session forward realized variance

**Disposition: TEST_COMPLETED_REJECT.** The frozen daily tail-event incidence feature worsened OOS forecast loss versus the trailing-RV20 baseline. This is forecast-only evidence, not trading alpha or causal evidence.

## Source and population

- MEXC Futures Actions run 48133793141, artifact 16212166674.
- Exact ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; full ZIP CRC check passed.
- Raw catalogue: 1,180 perpetual contracts; Trend Quality active cross-margin predicate selected 1,167.
- All 1,167 eligible contracts had a retained candle file. No category, quote, settlement, familiarity, liquidity or age filter was applied.
- The eligible symbol-set SHA-256 is 2f7e87a6d53a454f6cc8b35ab8234b3713bf96c855d20a6803e74cc75ae2425e.
- All candle files were checked against their coverage-file hashes, row counts, date bounds and OHLC invariants. The two PARTIAL_ROW_QUARANTINE symbol sidecars were also checked by SHA-256; only the validated candle CSV rows were used. No quarantined malformed row was repaired or restored.
- 939 symbols generated at least one usable signal/target window. 152 met the frozen minimum of 100 training and 20 OOS observations. The rest were retained in the source universe but not model-ready for this specification.
- Training contained 94,850 symbol-date observations. OOS contained 162,336 paired symbol-date observations over 1,068 dates, with 152 contributing symbols on every date.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The cohort is selected from a later current catalogue snapshot and cannot be treated as a historically complete MEXC universe.

## Frozen hypothesis and construction

The question was whether unusually large daily moves recurring in the same contract over the latest 20 consecutive daily returns add information about the next five-session variance target beyond the level of trailing RV20.

For decision date t, known after the close of the daily bar ending at t:

- Calculate close-to-close log returns only across adjacent UTC daily bars exactly 86,400 seconds apart.
- Estimate a robust scale from the median absolute value of the 60 returns t-79 through t-20, divided by 0.67448975.
- Count threshold exceedances among returns t-19 through t, where an exceedance is an absolute return greater than 2.5 robust-scale units. The augmented feature is log1p(count).
- Baseline feature is log mean squared return over the same latest 20 returns.
- Target is log sum of squared returns over the next five consecutive daily returns.
- Fit per-symbol OLS models on training data only: baseline has intercept + log-RV20; augmented adds log1p tail-event count.
- Training decision labels end 2023-12-26. Decision labels 2023-12-27 through 2023-12-31 are purged. OOS labels run 2024-01-01 through 2026-12-03.
- Missing dates split return runs; no missing candle was bridged or interpolated.
- Primary metric is date-first mean QLIKE, with symbols averaged within each OOS date and dates equally weighted. Paired improvement is baseline QLIKE minus augmented QLIKE.
- Uncertainty uses a circular seven-date moving-block bootstrap over the 1,068 paired OOS date-level improvements (5,000 replications; seed 20261211).

The threshold signal is a **daily tail-event proxy**, not a formally identified high-frequency jump measure. The available archive contains daily bars, not tick/intraday data needed for formal jump decomposition.

## OOS result

| Metric | Baseline: RV20 | Augmented: RV20 + tail incidence |
|---|---:|---:|
| Date-first mean QLIKE | -3.070821 | -3.000310 |
| Date-first mean log-RMSE | 1.011321 | 1.028661 |

- Baseline-minus-augmented QLIKE improvement: **-0.070510** (negative means augmented is worse).
- Circular seven-date bootstrap 95% interval: **[-0.088858, -0.054092]**, entirely below zero.
- Augmented log-RMSE is **1.7145% worse** than baseline.
- Point estimate and interval both favor the simpler RV20 baseline. The frozen rejection condition is met.

The QLIKE difference was negative in each OOS calendar segment: 2024 **-0.083737** (366 dates), 2025 **-0.054414** (365 dates), and 2026 through 2026-12-03 **-0.073578** (337 dates). This consistency does not overcome the cohort and sample limitations; it describes the tested frozen specification only.

## Disposition and limitations

**TEST_COMPLETED_REJECT** for the frozen tail-event-incidence predictor and current-catalogue survivor cohort. Do not tune the threshold, windows, estimator, regression or chronology, or reopen this specification as a cosmetic variant.

This is an exploratory in-session design, not confirmatory evidence. The forecast target is a five-session squared-return variance proxy, not intraday realized variance. OOS targets overlap across adjacent dates; the block bootstrap addresses serial dependence approximately. Current-catalogue survivor bias and historical membership are unresolved. No portfolio, costs, execution, funding, or strategy returns were tested. **No validated/promotable trading alpha is established.**

## Reproduction

- Frozen plan: PLAN.md
- Main analysis: analyze.py
- Independent verifier: independent_verify.py
- Machine-readable result: results.json
- Independent audit: INDEPENDENT_AUDIT.md

Running analyze.py against the pinned ZIP regenerates oos_date_results.csv and symbol_results.csv. Their SHA-256 hashes from the completed run are recorded in results.json; those generated CSVs are not committed separately.
