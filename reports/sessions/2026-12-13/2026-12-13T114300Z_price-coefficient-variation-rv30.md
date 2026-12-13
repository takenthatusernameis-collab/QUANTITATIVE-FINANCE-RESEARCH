# Session report — 2026-12-13 MEXC priceCoefficientVariation calibration test

**Session date:** 2026-12-13. **Parent:** issue #118. **Disposition:** TEST_COMPLETED_INCONCLUSIVE.  
**Pre-outcome freeze commit:** c93fece3bd415af272f396f7107bae2489937f54. The freeze was committed before outcome calculation; the initially authored wall-clock label was subsequently replaced by this immutable commit reference to avoid a future-dated timestamp.

## Wait and preparation

The requested terminal wait exceeded six minutes through successive one-second waits. The execution plan was refined to reconcile current main, avoid every listed prior mechanism, screen no more than three candidates, freeze before outcomes, run one real-data test, independently reproduce, and prepare a bounded successor.

## Repository reconciliation

The current README superseded the previous agent's #107 assignment. Active task was issue #118, started 2026-12-13T10:34:19Z with deadline 2026-12-18T10:34:19Z. The exact pinned offline artifact was downloaded through the authorized GitHub Actions artifact connector; no MEXC endpoint was contacted.

## Source verification

Artifact 16212166674 / run 48133793141. SHA-256:
`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
ZIP CRC passed. Exact active cross-margin predicate reproduced 1,167 of 1,180. All 1,167 selected candle-member hashes matched coverage.csv.

## Candidate screen and freeze

Three current-snapshot metadata candidates were compared: priceCoefficientVariation (selected, 10/12), riskLimitMode (9/12), and marketOrderPriceLimitRate1 (8/12). The pre-outcome freeze is committed at [c93fece](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/c93fece3bd415af272f396f7107bae2489937f54). The exact hypothesis, cohort, 31-close window, controls, metric, permutation design and terminal decision rule are recorded in the experiment preregistration.

## Empirical result

1,100 of 1,167 contracts met the fixed 31-consecutive-close window (2026-11-07 through 2026-12-07); 67 were not ready. All categories, quote denominations and settlement denominations remain represented in the audit.

Baseline adjusted R² 0.2351018055; augmented 0.2770142680. The coefficient on log(priceCoefficientVariation) was +0.5612745231. A 5,000-draw within-typeLabel × quoteCoin residualized-feature permutation (seed 20261213) yielded p=0.00019996. Five strata with at least five observations were permuted; smaller strata of sizes 4,4,1,2,2 were left unchanged.

A singleton raw typeLabel=3 fixed-effect cell has leverage 1.0, so full-sample HC3 is mathematically non-estimable. Although Statsmodels emitted a finite nominal covariance, it is not accepted. The singleton-excluded n=1,099 sensitivity yielded HC3 SE 0.12192556 and 95% interval approximately [0.3223,0.8002], but it is not a replacement primary test. Therefore disposition is TEST_COMPLETED_INCONCLUSIVE under the frozen rule.

## Independent reproduction

A materially separate standard-library/NumPy implementation parsed the ZIP without pandas/Statsmodels, reverified all 1,167 candle-member hashes, rebuilt the outcome and reproduced n=1,100, both adjusted R² values, coefficient and permutation p-value. It independently identified the singleton leverage issue and reproduced the singleton-excluded HC3 sensitivity.

## Repository updates

Added the frozen experiment folder (preregistration, results, machine-readable results, primary analysis, independent reproduction source and audit). Updated README, experiment registry, human alpha leaderboard, predictive-mechanism JSON ledger and successor task pointer. Issue #118 closed; issue #119 created.

## Interpretation and boundaries

This is a current 2026-12-08 catalogue-snapshot descriptive calibration association. Field semantics and historical values are not established. It is not a historical point-in-time forecast, causal claim or trading alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Protected separate 256-panel indices 584–730 were not accessed.
