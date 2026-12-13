# Results — relative tick granularity and trailing RV30

**Disposition: TEST_COMPLETED_REJECT (exploratory cross-sectional calibration association only).**

The frozen directional prediction was negative: coarser relative tick size was expected to be associated with lower measured close-to-close RV. The estimated conditional association was positive, opposite the prediction.

## Source and universe

- MEXC run 48133793141; artifact 16212166674.
- Exact ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC test passed.
- Raw catalogue: 1,180 unique perpetual contracts.
- Exact active cross-margin predicate: 1,167 contracts; all 1,167 retained in membership.
- 1,100 model-ready contracts had 31 consecutive closes from 2026-11-07 through 2026-12-07; 67 retained in membership but not fitted.
- All 1,167 selected raw candle-member SHA-256 values matched the corresponding `coverage.csv` manifest entries; six malformed candle rows remain quarantined and unrepaired.
- Cohort category counts: crypto 776, equity 162, commodity 22, FX 6, unclassified 201.
- Ready category counts: crypto 775, equity 98, commodity 22, FX 6, unclassified 199.
- Ready quote counts: USDT 1,028; USDC 41; USD1 21; USD 10.

## Frozen model

Feature: (x_i=\log(priceUnit_i/close_{i,2026-12-07})).

Target: log of the sum of squared consecutive close-to-close log returns over the 30 daily intervals ending 2026-12-07.

Baseline controls: intercept, raw typeLabel fixed effects, quoteCoin fixed effects, log close, log(maxLeverage), log(maintenanceMarginRate). Augmented model adds log relative tick size. Same 1,100 contracts in both models.

## Results

| Measure | Baseline | Augmented |
|---|---:|---:|
| N | 1,100 | 1,100 |
| Adjusted R² | 0.33743014 | 0.35294393 |

- Adjusted R² increment: +0.01551378.
- log(relative tick) coefficient: **+0.18014612**, opposite the frozen negative prediction.
- HC3 standard error: 0.04225840.
- HC3 95% CI: **[+0.09732117, +0.26297106]**.
- HC3 two-sided p: 0.00002017.
- Within-typeLabel × quoteCoin residual-permutation p: **0.00019996** (5,000 replications, seed 20261213, plus-one correction).
- Permutation-null 2.5%/97.5% quantiles: [-0.07073643, +0.06507963].
- Unadjusted Spearman rho: +0.45393440 (p=5.10e-57).
- Ten strata; sizes 687, 339, 36, 15, 10, 4, 4, 2, 2, 1.

## Interpretation

The association is strongly positive, not negative: contracts with coarser current relative tick size had higher trailing RV30 in this cross-section, conditional on the frozen controls. The adjusted R² increased, but this does not rescue the preregistered directional prediction. Under the frozen decision rule the candidate is rejected.

This is not causal evidence, a historical prediction, or trading alpha. `priceUnit` is a single 2026-12-08 catalogue snapshot; it does not establish historical tick rules during the return window. Cross-sectional common shocks, omitted contract design and current-active survivorship remain. HC3 and within-stratum residual permutation do not fully remove cross-sectional dependence. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.
