# Pre-outcome freeze — MEXC index-origin breadth and idiosyncratic volatility

**Experiment ID:** 20261213-index-origin-breadth-idio-rv  
**Freeze timestamp:** 2026-12-13T10:31:00Z  
**Source:** MEXC Futures run 48133793141 / artifact 16212166674  
**Archive SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Difficulty:** MEDIUM; maximum four substantive cycles or five calendar days.  
**Claim class:** exploratory cross-sectional association; not predictive alpha, causal evidence or trading alpha.

## Candidate screening decision

Three materially distinct mechanisms were screened using metadata/data availability only; no target outcomes were calculated:

| Candidate | Plausibility | Distinctness | Point-in-time field | Breadth | OOS/measurement feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Reported indexOrigin token breadth → market-adjusted residual RV30 | 2 | 2 | 1 | 2 | 2 | 1 | 10 | Selected |
| Current zero-fee designation → trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | 10 | Not selected; fee status is current snapshot and direct fee-rate overlap |
| Contract createTime-to-openingTime delay → early-life RV | 1 | 1 | 1 | 2 | 1 | 1 | 7 | Not selected; too close to prior contract-age maturation study |

Scores are research-priority judgments, not probabilities or alpha estimates. The separate prior cross-category typeLabel=0 shock → typeLabel=2 equity forecast candidate was found infeasible before outcomes: all target typeLabel=2 listings begin after the frozen training cutoff, leaving zero training-ready symbols. No model was fitted for that candidate.

## Hypothesis

Among the exact 1,167 active cross-margin MEXC perpetuals, a larger number of distinct origin tokens in the current snapshot's indexOrigin field is associated with lower 30-session market-adjusted residual return variance. The mechanism is that broader reported index-origin composition may be associated with less idiosyncratic price noise. The field's semantics are not independently established; this is a descriptive proxy test, not a claim that every token is an independent live price feed.

Directional prediction: the coefficient on log(1 + distinct indexOrigin token count) is negative after raw typeLabel and quoteCoin fixed effects.

## Exact cohort and sample

- Verify ZIP SHA-256 and CRC before parsing. Rebuild exact membership: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed not false, non-empty symbol; expected 1,167/1,180.
- Retain all membership, categories, quote/settlement denominations and ragged-history reasons in the audit. No category/quote filter defines universe membership.
- Feature: number of distinct non-empty indexOrigin strings in the 2026-12-08 catalogue snapshot. Missing/empty origin lists are missing, not zero.
- Outcome window: 30 consecutive daily log returns ending 2026-12-07, derived from 31 consecutive validated daily closes from 2026-11-07 through 2026-12-07. No gaps, interpolation, row repair or bridging.
- For each day, market return is the equal-weight mean of all model-ready eligible cohort returns, excluding the focal symbol (leave-one-out). Residual return is focal return minus that date's leave-one-out market return. Outcome is log(mean of squared 30 residual returns).
- Require at least 100 leave-one-out market members per date. Report raw typeLabel/category/quote/settlement readiness and all exclusions.

## Frozen model and inference

- OLS cross-sectional model: intercept + raw typeLabel fixed effects + quoteCoin fixed effects; augmented model adds log(1 + distinct indexOrigin token count).
- Primary coefficient: augmented model's indexOrigin breadth coefficient. Report HC3 standard error and 95% confidence interval.
- Secondary inference: 5,000 within-typeLabel × quoteCoin residual permutations of the focal feature, fixed seed 20261213. Preserve each stratum's feature distribution; strata with fewer than five symbols are not permuted and are reported.
- Report sample size, missingness, feature distribution, residual-RV distribution, coefficient, HC3 uncertainty, adjusted R², permutation p-value and influence/concentration diagnostics.
- Advance only if the coefficient is negative, its HC3 95% interval is wholly below zero, the within-stratum permutation p-value is <=0.05, and the result is not dominated by a tiny number of symbols. Reject only if the interval is wholly positive; otherwise INCONCLUSIVE.

## Limitations and safeguards

The feature is a single current snapshot observed 2026-12-08, while the outcome window ends 2026-12-07. This is a near-contemporaneous cross-sectional association, not a historical point-in-time forecast, causal effect or executable strategy. UTC daily bars may not align with underlying equity/commodity cash-market sessions. Cross-sectional residual dependence may make HC3/permutation uncertainty optimistic; disclose this. Do not infer historical index-origin composition.

Verify all 1,167 selected candle-member hashes against coverage.csv and preserve source-quarantined rows without repair. Keep source_acceptance and historical_universe_acceptance NOT_ESTABLISHED. No new market-data requests, workflows/dispatches, future capture, trading, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not access protected separate 256-panel indices 584–730.