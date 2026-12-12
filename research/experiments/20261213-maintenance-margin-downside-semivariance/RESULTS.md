# Results — MEXC maintenance margin rate and downside semivariance

**Disposition: TEST_COMPLETED_INCONCLUSIVE (exploratory cross-sectional calibration association; not confirmatory).**

## Source and cohort

- Exact archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC test passed.
- Catalogue: 1,180 unique MEXC perpetuals.
- Exact active cross-margin predicate: 1,167 contracts.
- Model-ready: 1,100 contracts with exactly 31 consecutive daily closes from 2026-11-07 through 2026-12-07, yielding 30 returns.
- Not model-ready: 67; retained in universe, excluded only from this fixed-window calculation.
- Cohort categories: 776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified.
- Ready categories: 775 crypto, 98 equity, 22 commodity, 6 FX, 199 unclassified.
- Cohort quote coins: USDT 1,095; USDC 41; USD1 21; USD 10.
- Ready quote coins: USDT 1,028; USDC 41; USD1 21; USD 10.
- No quote or category filter was applied.

## Model

Baseline: log(30-session downside semivariance) on intercept, raw typeLabel fixed effects, quoteCoin fixed effects and log(maxLeverage).

Augmented: same sample and controls plus log(maintenanceMarginRate).

| Measure | Baseline | Augmented |
|---|---:|---:|
| N | 1,100 | 1,100 |
| Adjusted R² | 0.28346531 | 0.31410964 |

- Adjusted R² increment: +0.03064433.
- log(maintenanceMarginRate) coefficient: **−0.60580702**.
- HC3 standard error: 0.08698885.
- HC3 z: −6.96419.
- Two-sided asymptotic p-value: 3.30e−12.
- HC3 95% confidence interval: [−0.77630204, −0.43531200].
- Freedman–Lane-style within-typeLabel × quoteCoin residual permutation: 5,000 replications, seed 20261213, two-sided absolute partial-correlation p = 0.00019996 (zero exceedances; plus-one correction).
- Partial correlation after baseline controls: −0.20891144.
- Unadjusted Spearman maintenanceMarginRate/downside-semivariance rho: −0.35347362, p = 1.02e−33.
- MaintenanceMarginRate/maxLeverage Spearman rho: −0.70915146. This substantial collinearity is why the baseline explicitly controls for maxLeverage.

## Interpretation and limitations

Within this one cross-section, higher current maintenance-margin rates are associated with lower trailing downside semivariance after controlling for raw typeLabel, quote denomination and maximum leverage. This is not evidence that maintenance-margin policy caused lower volatility or that the settings were in force during the historical return window: the catalogue is a single 2026-12-08 snapshot and historical risk-parameter snapshots are unavailable.

The candidate was chosen after an initial in-session descriptive regression preview. The final incremental model and permutation test therefore remain exploratory and subject to candidate-selection exposure. HC3 and within-stratum permutation do not fully remove dependence from common market shocks, omitted contract characteristics, risk-tier design or survivor selection. The permutation p-value is not a substitute for independent time periods or historical point-in-time margin settings.

**Conclusion:** retain as an exploratory calibration association; do not promote as predictive alpha, causal evidence or a trading strategy. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
