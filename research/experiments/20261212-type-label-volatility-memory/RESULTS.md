# Results — MEXC maximum-leverage / trailing realized-volatility calibration

**Disposition: TEST_COMPLETED_ADVANCE (exploratory cross-sectional calibration association only).** This is not a forecast, causal claim, trading strategy or alpha result.

## Data and sample

- Source: MEXC run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed; all 1,180 candle gzip-member SHA-256 values matched `coverage.csv`.
- Raw catalogue: 1,180 perpetuals; exact active cross-margin predicate: 1,167 unique symbols.
- All 1,167 remain in the declared universe. 1,100 had 30 consecutive daily close-to-close returns ending 2026-12-07; 67 lacked the complete frozen window or a valid positive maxLeverage.
- Ready raw typeLabel counts: 0=748, 2=347, 3=1, 4=4. Quote counts: USDT=1,028, USDC=41, USD1=21, USD=10.
- All quote denominations were retained. No semantic category classifier or category/quote filter was used.
- Realized variance is the sum of 30 squared consecutive daily close-to-close returns from 2026-11-08 through 2026-12-07. The required previous close is 2026-11-07.

## Frozen comparison

Baseline OLS: log(RV30) on an intercept, raw typeLabel fixed effects and quoteCoin fixed effects.

Augmented OLS: same sample and controls plus log(maxLeverage). HC3 heteroskedasticity-robust inference is used for the added coefficient. This is a contemporaneous cross-sectional association using a single current catalogue snapshot.

| Measure | Baseline | Augmented |
|---|---:|---:|
| Ready contracts | 1,100 | 1,100 |
| Adjusted R² | 0.21272509 | 0.22124865 |

- Adjusted R² change: **+0.00852356**.
- log(maxLeverage) coefficient: **−0.18018608**.
- HC3 standard error: **0.05552951**.
- HC3 z: **−3.24487**.
- Two-sided asymptotic p-value: **0.00117504**.
- HC3 95% confidence interval: **[−0.28902191, −0.07135024]**.
- Unadjusted Spearman rho: **+0.02747712**, p=**0.36258592** (not significant).

Under the frozen decision rule, the conditional coefficient is negative and significant and adjusted R² increases, so the test is **TEST_COMPLETED_ADVANCE**. The non-significant unadjusted Spearman association is an important qualification: the result is conditional on the raw typeLabel and quote controls, not a broad monotonic relationship across all contracts.

## Candidate-switch record

The first frozen typeLabel-specific HAR-RV candidate was infeasible under its unchanged >=20-symbol-per-group rule: 160 symbols met the per-symbol training/OOS readiness rule, but all 160 had raw typeLabel 0 and none had raw typeLabel 2. The threshold was not weakened and no outcomes were computed for that candidate.

The gap-duration alternative was rejected as too close to the explicitly excluded calendar/stale-bar family. The third candidate, maxLeverage / RV30 calibration, was then frozen in the PLAN addendum before outcome calculation.

## Interpretation and limitations

MEXC's public contract-info documentation defines `maxLeverage` as a contract maximum leverage field. It separately exposes country-configured maximum leverage and custom risk-limit tiers. The field tested here is the catalogue-level contract value, not an individual account's effective leverage, selected position leverage or a tier-specific limit. See [MEXC Get Contract Info](https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-info) and [Get Risk Limits](https://www.mexc.co/api-docs/futures/account-and-trading-endpoints/get-risk-limits).

The catalogue is observed on 2026-12-08; no historical leverage-limit snapshots are available in this test. The realized-volatility window ends 2026-12-07. This is a current-snapshot cross-sectional association, not evidence that leverage limits were historically set in response to volatility, and not a causal risk-policy evaluation. Omitted variables, contract maturity, market capitalization, contract sizing and risk-limit design may explain the conditional association. The lack of a significant unadjusted rank correlation further cautions against a simple general relationship.

Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No trading costs, portfolio construction, funding, execution or P&L were evaluated. **No validated/promotable trading alpha is established.**
