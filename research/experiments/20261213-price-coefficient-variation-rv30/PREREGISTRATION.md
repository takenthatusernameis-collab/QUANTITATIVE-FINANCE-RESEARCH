# Pre-outcome freeze — MEXC priceCoefficientVariation and trailing realized variance

**Experiment ID:** 20261213-price-coefficient-variation-rv30  
**Pre-outcome Git commit:** `c93fece3bd415af272f396f7107bae2489937f54` (created before the outcome calculation)  
**Source:** MEXC Futures run 48133793141 / artifact 16212166674  
**Archive SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Difficulty:** LOW; maximum two substantive cycles or two calendar days, whichever comes first.  
**Claim class:** exploratory cross-sectional snapshot association; not forecast, causal effect or trading alpha.

## Candidate screen (metadata and prior-work review only)

| Candidate | Plausibility | Distinctness | Point-in-time validity | Breadth | Measurement feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MEXC priceCoefficientVariation vs trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | 10 | Selected |
| riskLimitMode (CUSTOM vs INCREASE) vs trailing downside semivariance | 1 | 2 | 1 | 2 | 2 | 1 | 9 | Not selected; risk-limit configuration overlap with prior leverage/margin calibration |
| marketOrderPriceLimitRate1 vs trailing RV30 | 1 | 1 | 1 | 2 | 2 | 1 | 8 | Not selected; closely related price-control metadata and likely redundant with selected field |

Scores are ordinal research-priority judgments, not probabilities. The selected field is a current MEXC contract-metadata snapshot; historical values are unavailable. Do not describe it as a historical predictor.

## Hypothesis

Across the exact 1,167 active cross-margin MEXC perpetual catalogue members, higher reported `priceCoefficientVariation` is associated with higher trailing 30-session realized variance after conditioning on raw `typeLabel`, `quoteCoin`, and `maxLeverage`.

Economic interpretation is deliberately limited: this tests whether an exchange-reported contract price-control parameter is calibrated to recent realized volatility. The exact operational semantics and historical stability of this field are not independently established.

## Frozen cohort and outcome

- Verify archive SHA-256 and ZIP CRC before parsing.
- Rebuild membership exactly: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty `symbol`; expected 1,167/1,180.
- Preserve all categories, quote/settlement denominations, catalogue members and ragged-history reasons. No category/quote membership filters.
- Verify every used candle member SHA-256 against `coverage.csv`.
- Outcome: log of mean squared 30 daily close-to-close log returns ending 2026-12-07. Require 31 consecutive valid closes from 2026-11-07 through 2026-12-07; no gaps, interpolation, bridging or repair.
- Feature: numeric `priceCoefficientVariation` from the exact 2026-12-08 catalogue snapshot. Missing/invalid values remain missing, never zero.
- Model-ready symbols are determined only by the frozen complete-window rule, not outcomes.

## Frozen model and inference

- Baseline OLS: intercept + raw `typeLabel` fixed effects + `quoteCoin` fixed effects + log(1 + `maxLeverage`).
- Augmented OLS adds log(`priceCoefficientVariation`).
- Primary statistic: augmented model's coefficient on log(`priceCoefficientVariation`), HC3 standard error and 95% confidence interval.
- Secondary inference: 5,000 within-`typeLabel` × `quoteCoin` residual permutations of the focal feature, seed 20261213. Strata with fewer than five symbols are not permuted and must be disclosed.
- Report n, readiness, feature distribution, outcome distribution, coefficient, HC3 interval, adjusted R², permutation p-value, leverage/influence and category/quote/settlement coverage.
- Advance only if coefficient is positive, HC3 95% interval wholly above zero, permutation p <= 0.05, and no small set of symbols dominates. Reject only if interval wholly below zero; otherwise INCONCLUSIVE. Numerical singularity or unestimable uncertainty is INCONCLUSIVE, not permission to change the model.

## Limitations and safeguards

This is a current-snapshot descriptive calibration association. It is not a historical point-in-time forecast, causal effect or executable strategy. The feature's operational semantics, historical values and relation to realized volatility are not independently established. Current-catalogue survivorship and cross-sectional dependence remain. Preserve source_acceptance and historical_universe_acceptance as NOT_ESTABLISHED. No validated/promotable trading alpha is established.

No new market-data requests, other-venue data, workflow edits/dispatches, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not access the separate protected 256-contract panel or candle indices 584–730.
