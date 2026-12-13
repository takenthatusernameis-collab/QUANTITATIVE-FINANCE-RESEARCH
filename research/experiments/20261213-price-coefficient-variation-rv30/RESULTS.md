# Results — MEXC priceCoefficientVariation versus trailing RV30

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** Exploratory current-snapshot cross-sectional calibration association only; not a historical forecast, causal effect or trading alpha.

## Data integrity and cohort

- Source: run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Exact active cross-margin predicate reproduced 1,167/1,180.
- All 1,167 selected candle-member hashes matched `coverage.csv`.
- Frozen complete-window rule: 31 consecutive closes from 2026-11-07 through 2026-12-07; 30 close-to-close log returns.
- 1,100 model-ready; 67 not ready. No interpolation, gap bridging, row repair or performance-based selection.
- Model-ready raw typeLabel counts: 0=748, 2=347, 4=4, 3=1.
- Quote counts: USDT=1,028, USDC=41, USD1=21, USD=10. All 1,167 cohort members and settlement denominations remain in the audit.
- Feature values: 0.004 (8), 0.05 (12), 0.1 (42), 0.2 (169), 0.4 (935), 0.6 (1).

## Frozen model and primary result

Outcome is log mean squared 30-session daily close-to-close log return. Baseline includes intercept, raw typeLabel fixed effects, quoteCoin fixed effects and log(1+maxLeverage). Augmented model adds log(priceCoefficientVariation).

- Baseline adjusted R²: **0.235102**.
- Augmented adjusted R²: **0.277014**.
- Augmented log(priceCoefficientVariation) coefficient: **+0.561275**.
- Nominal Statsmodels HC3 SE: 0.121926; nominal 95% interval [0.322305, 0.800244].
- 5,000 within-typeLabel × quoteCoin residualized-feature permutations, seed 20261213: **p=0.000200**.
- Only five strata had at least five observations and were permuted; the remaining small strata (sizes 4, 4, 1, 2, 2) were not permuted.

## Critical inference limitation

The full-sample design contains a singleton raw typeLabel=3 stratum (one symbol). Its fixed-effect dummy gives that observation leverage 1.0, making full-sample HC3 variance mathematically non-estimable. Statsmodels returns a finite numerical value in this configuration, but that value is not accepted as a valid full-sample HC3 interval. The nominal interval above is disclosed for diagnostics only and must not be used for the frozen decision.

A prespecified-policy-compatible diagnostic excluding the singleton solely to assess HC3 estimability (n=1,099; not a replacement primary sample) gives coefficient +0.561275, HC3 SE 0.121926 and 95% interval [0.322305, 0.800244]. This is positive but is a sensitivity, not the frozen full-sample inferential test. The five-stratum permutation result is also positive but does not cure the missing full-sample HC3 estimate or establish historical calibration.

## Conclusion

The point estimate, adjusted R² change and stratified permutation are directionally strong, but the frozen advance rule requires an estimable full-sample HC3 interval. Because the singleton typeLabel=3 observation makes it non-estimable, the result is **TEST_COMPLETED_INCONCLUSIVE**. Do not silently drop the singleton, collapse categories, change controls, or reinterpret the sensitivity as the primary result.

The field is a current 2026-12-08 catalogue snapshot. Its operational semantics, historical values and relation to realized volatility are not independently established. This is a descriptive calibration association, not a point-in-time forecast, causal claim or executable strategy. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

See [pre-outcome freeze](PREREGISTRATION.md), [independent reproduction](INDEPENDENT_REPRODUCTION.md), [machine results](results.json) and [session report](../../../reports/sessions/2026-12-13/2026-12-13T114300Z_price-coefficient-variation-rv30.md).
