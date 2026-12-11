# Cross-sectional left-skewness → five-session forward realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE**  
**Claim class:** forecast diagnostic only; not trading alpha.  
**Run date:** 2026-12-11. The design was frozen in-session before this candidate's outcome calculation, so evidence is exploratory/non-confirmatory.

## Data integrity and cohort

- Exact MEXC Futures archive: run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; full ZIP CRC passed.
- Raw catalogue: 1,180 perpetual contracts.
- Exact Trend Quality predicate: 1,167 active cross-margin perpetuals; all categories and quote/settlement denominations retained.
- Six exact quarantined OHLCV rows were excluded by symbol/timestamp; no prices repaired or interpolated.
- 1,527 eligible date-level cross-sections had at least 100 model-ready symbols; median cross-section 252, maximum 1,115.
- Training: 454 dates, 2022-09-29 through 2023-12-26. OOS: 1,066 dates, 2024-01-01 through 2026-12-01.
- Training begins later than the nominal start because the frozen minimum of 100 ready symbols was not met earlier.

## Results

| Measure | Result |
|---|---:|
| Training coefficient on negative standardized-return skewness | +0.014944 |
| Baseline OOS mean QLIKE | 0.28561460 |
| Augmented OOS mean QLIKE | 0.28798016 |
| Delta (augmented − baseline) | +0.00236556 |
| Relative QLIKE change | +0.8282% (worse) |
| 95% seven-observation block interval for delta | [-0.00021964, +0.00512210] |
| Bootstrap draws | 5,000 |

The training coefficient has the predicted positive sign, but the augmented forecast has worse point-estimate QLIKE. The uncertainty interval includes zero and modest improvement as well as deterioration. The frozen advance criterion is not met; the reject criterion is also not met.

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** Do not tune, redefine, reverse, or reopen this specification.

## Independent reproduction

A separate standard-library CSV/gzip implementation reconstructed the cohort directly from the ZIP, recomputed symbol-date windows, cross-sectional skewness, medians, OLS fits, smearing, QLIKE and the same circular block bootstrap. It reproduced:
- 1,167 eligible symbols, 1,527 date cross-sections, 454 training dates and 1,066 OOS dates;
- training coefficient +0.014944155962;
- baseline QLIKE 0.285614598571;
- augmented QLIKE 0.287980159809;
- delta +0.002365561237;
- 95% interval [-0.000219642258, +0.005122102202].

Primary and independent calculations agree to floating-point tolerance.

## Literature and novelty boundary

Cross-sectional skewness is an established return-distribution concept, not a novel statistic. Oh and Wachter (2022) document cross-sectional return skewness and its relation to fat-tailed idiosyncratic events; see [Cross-Sectional Skewness](https://doi.org/10.1093/rapstu/raab023). Kaiser and co-authors examine higher cross-sectional moments as predictors of stock-market returns; see [Higher moments matter!](https://doi.org/10.1002/rfe.1121). The present test is narrower and different in target: daily cross-sectional left-skewness of standardized MEXC perpetual returns as a predictor of subsequent cross-sectional median realized variance, conditional on median RV20. That distinction is a testable transfer question, not a novelty or alpha claim.

## Limitations

- Current-catalogue survivor cohort; historical listing/delisting membership remains unresolved.
- The 100-symbol date-level minimum and common ready set create time-varying composition; the cohort is not a point-in-time historical universe.
- The predictor is sensitive to cross-sectional composition and fat tails; no robust alternative skew estimator was searched after outcomes.
- The forecast target is a cross-sectional median, not portfolio return or tradable P&L.
- No transaction-cost model is relevant to this forecast-only diagnostic.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
- No validated/promotable trading alpha is established.

No new MEXC or other-venue requests, workflow dispatches, schedule changes, future capture, paper/mock trading, live trading, capital deployment, credentials or protected 256-panel index access occurred.
