# Preregistered exploratory test — MEXC type-label heterogeneity in volatility memory

**Task:** Issue #111. **Freeze timestamp:** 2026-12-12T21:12:00Z.  
**Status:** FROZEN BEFORE OUTCOME CALCULATION. **Claim class:** forecast diagnostic only; not trading alpha or causal evidence.

## Candidate screen (0–2 per component)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological feasibility | Materiality | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| MEXC raw typeLabel group differences in HAR volatility-memory slopes | 2 | 2 | 1 | 2 | 2 | 1 | 10/12 |
| Elapsed calendar time between observed bars as a variance exposure | 2 | 1 | 2 | 1 | 2 | 1 | 9/12 |
| Long-run turnover persistence as a forward-RV predictor | 2 | 1 | 2 | 2 | 2 | 1 | 10/12 |

Candidate 2 is too close to the explicitly excluded calendar/stale-bar family. Candidate 3 is too close to prior turnover-surprise, activity-concentration and volume-conditioned-pressure tests. Candidate 1 is selected because it tests a structural difference in volatility-memory dynamics between two MEXC-native metadata groups, rather than a new volume/price signal.

## Frozen hypothesis

**Mechanism:** MEXC's raw contract `typeLabel` may distinguish product groups with different volatility-memory dynamics. The slopes linking recent daily, weekly and monthly realized variance to the next five-session realized variance may differ between raw typeLabel 0 and raw typeLabel 2 contracts.

**Directional prediction:** Allowing the three HAR-RV slopes to differ for typeLabel 2 will reduce date-first out-of-sample QLIKE versus a pooled-slope baseline. This is a joint incremental forecast test; no individual coefficient sign is pre-specified.

**Important label limitation:** typeLabel is taken literally from the single MEXC catalogue snapshot dated 2026-12-08. It is a fixed current-snapshot cohort descriptor, not a historically verified point-in-time category. The study is conditional on the current active survivor cohort and cannot establish historical category membership, causal category effects or category-wide generalization. No semantic remapping or other classifier is permitted.

## Exact data, membership and fields

- Source archive: MEXC run 48133793141 / artifact 16212166674.
- Frozen ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- The archive must pass SHA-256 and ZIP CRC before use.
- Universe: exact active cross-margin predicate on the 1,180-record raw catalogue: futureType=1; positionOpenType in {2,3}; state=0; apiAllowed is not false; nonempty unique symbol. Preserve every one of the resulting 1,167 members and all quote/settlement denominations.
- Group variable: exact raw integer typeLabel. Main comparison groups are 0 and 2. Raw labels 3, 4, missing/other remain in universe reconciliation but are not pooled into either group or assigned inferred semantics.
- Prices: validated daily close from MEXC candle members; consecutive UTC daily bars only. No gap bridging, forward fill, interpolation or repaired quarantined rows.

## Feature, target and information timing

At decision date t:
- r_t = close_t / close_(t-1) - 1, only when timestamps are exactly one UTC day apart.
- RV1_t = r_t².
- RV5_t = sum of the five most recent consecutive daily squared returns ending at t.
- RV22_t = sum of the 22 most recent consecutive daily squared returns ending at t.
- Features are log(max(RV, 1e-12)).
- Target Y_(t,5) = log(max(sum(r_(t+1)²,...,r_(t+5)²),1e-12)), requiring five consecutive future daily returns.

No future return enters any feature. All 22-return feature windows and five-return targets must be fully consecutive.

## Models and evaluation

- Baseline: pooled OLS with a fixed intercept for each symbol and common slopes on log(RV1), log(RV5), log(RV22).
- Augmented: same sample, same symbol fixed intercepts, plus interactions of each of the three HAR features with indicator(typeLabel=2). typeLabel=0 is the reference group.
- Fit coefficients on training data only. Require at least 100 complete training observations and 20 complete OOS observations per symbol. Require at least 20 eligible symbols in each main typeLabel group; otherwise mark the frozen test infeasible and do not weaken thresholds.
- Training decision dates: through 2023-12-26 inclusive; purge dates 2023-12-27 through 2023-12-31 so no five-session target overlaps OOS.
- OOS decision dates: 2024-01-01 through 2026-12-03 inclusive.
- Both models must use identical paired observations and all eligible symbols from groups 0 and 2.
- Convert log forecasts to positive variance forecasts using a training-only global Duan smearing factor per model.
- Primary metric: mean date-first QLIKE, first averaging within each date across all eligible symbol predictions, then equally across dates. QLIKE = y/f - log(y/f) - 1.
- Uncertainty: 5,000 circular moving-block bootstrap replications of paired date-level augmented-minus-baseline loss, block length seven eligible OOS dates, fixed seed 20261212.

## Decision rule

- ADVANCE only if augmented QLIKE is lower, the 95% block interval for augmented-minus-baseline loss is wholly below zero, and both typeLabel groups meet the frozen breadth minimum.
- REJECT if the 95% interval is wholly above zero.
- Otherwise INCONCLUSIVE. A wrong-sign or unstable coefficient pattern is reported as a limitation, not used to change the decision rule.
- The result is exploratory because the design was frozen in-session on a dataset previously used for related research. Do not call it confirmatory.

## Boundaries and exclusions

No new market-data requests, workflows/dispatches, future capture, external venue substitution, paper/mock/live trading, capital, credentials, schedule/cron or external automation changes. Do not access protected separate 256-panel candle indices 584–730. Keep source acceptance and historical-universe acceptance NOT_ESTABLISHED. Do not use funding as a predictor. Do not tune, reverse or re-window this test after observing outcomes.

**Completion requires the empirical result, an independent implementation path, source/hash reconciliation, registry/leaderboard/README updates, a timestamped report and one bounded successor task.**