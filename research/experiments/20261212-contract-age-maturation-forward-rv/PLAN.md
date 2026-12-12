# Contract age / market-maturation → five-session forward RV

**Disposition:** TEST_COMPLETED_INCONCLUSIVE (forecast-only; exploratory fixed-cohort result)

## Frozen question
Does log contract age add cross-sectional information about five-session forward realized variance after controlling for own-contract recent realized variance?

Economic rationale: newly listed perpetuals may undergo a market-discovery/participation maturation phase; the preregistered directional prediction is that older contracts have lower forward variance conditional on their recent variance history.

## Frozen definitions
- Universe: exact MEXC official snapshot predicate: perpetual, positionOpenType in {2,3}, state=0, apiAllowed != false, nonempty symbol (1,167 contracts).
- Model readiness: official snapshot openingTime present; at least 300 validated daily bars; no interpolation/forward fill; retain all eligible categories/quote/settlement types.
- Predictor: log(1 + elapsed days since official MEXC openingTime) at daily close.
- Target: log of sum of next five daily squared close-to-close log returns.
- Baseline predictors: log current daily squared return, log trailing 7-day sum of squared returns, log trailing 28-day sum.
- Augmented: baseline plus log contract age.
- Cross-sectional demeaning by date, then pooled OLS; training first 530 available dates, purged five dates; OOS final 230 dates.
- Primary metric: OOS MSE of date-demeaned log forward RV. Paired date-first mean loss difference; circular 7-date block bootstrap, 5,000 replicates, seed 20261212.
- Directional prediction: age coefficient negative. No tuning or alternate thresholds.

## Screening
Only one candidate was admitted. Alternative OHLC/range, volume-surprise, entropy, return-momentum, wick and volatility-persistence variants were excluded as already tested or explicitly prohibited by the current task.

## Integrity
Input: MEXC run 48133793141 / artifact 16212166674; archive SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. Historical universe and source acceptance remain NOT_ESTABLISHED. This is not a strategy or trading-alpha test.
