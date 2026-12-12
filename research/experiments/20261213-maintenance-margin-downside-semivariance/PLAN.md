# MEXC maintenance-margin schedule and trailing downside semivariance

**Disposition:** exploratory in-session cross-sectional calibration diagnostic; not confirmatory, predictive, causal, or trading alpha.

## Candidate screen

The bounded screen used only fields in the hash-pinned MEXC contract catalogue and daily OHLCV already retained in the acquisition artifact.

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Feasibility decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Maintenance margin rate vs 30-session downside semivariance, incremental to max leverage | 2 | 1 | 1 | 2 | 2 | 1 | **9** | Selected as exploratory risk-control calibration association |
| Liquidation fee rate vs downside semivariance | 1 | 2 | 1 | 2 | 2 | 0 | 8 | Not selected: only four distinct values; 1,074/1,167 equal 0.0002 |
| Market-order maximum depth level vs downside semivariance | 1 | 2 | 2 | 2 | 0 | 0 | 7 | Infeasible: constant value 20 for all 1,167 eligible contracts |

Scores are research-priority judgments, not probabilities. The selected variable is distinct from maximum leverage in definition (maintenance collateral boundary rather than leverage cap), but belongs to the same broad exchange risk-control family. The final model tests incremental association conditional on log(maxLeverage).

## Freeze and timing caveat

The candidate was selected after an initial in-session descriptive regression preview. Therefore this is **not a strict pre-outcome preregistration** and the nominal inference is exploratory. The incremental specification below was fixed before its final conditional calculation, but that does not erase the earlier preview or selection exposure.

## Frozen empirical specification

- Source: MEXC run 48133793141, artifact 16212166674, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Exact membership: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty unique symbol; no category or quote filter.
- Catalogue snapshot: 2026-12-08T20:23:38Z.
- Outcome window: 30 consecutive close-to-close returns from 2026-11-08 through 2026-12-07; required closes 2026-11-07 through 2026-12-07.
- Outcome: downside semivariance `sum(min(log(C_t/C_{t-1}),0)^2)`; dependent variable is its natural logarithm.
- Predictor: natural log of MEXC catalogue `maintenanceMarginRate`.
- Baseline controls: intercept, raw `typeLabel` fixed effects, `quoteCoin` fixed effects and log(maxLeverage).
- Augmented model: baseline plus log(maintenanceMarginRate).
- Inference: HC3 coefficient standard error and a 5,000-replication Freedman–Lane-style residual permutation within raw typeLabel × quoteCoin strata (seed 20261213).
- Decision: treat a nominally significant incremental association as exploratory only; no forecast, causal or alpha promotion from a single current-snapshot cross-section.

## Missingness and integrity

The full 1,167-member cohort remains the declared universe. Readiness is separate: only contracts with 31 exact, consecutive validated closes in the frozen window enter the 30-return model. No gap filling, forward filling, interpolation or repair is allowed. Quarantined rows are not used. All category, quote and settlement denominations remain represented in the cohort; no denomination conversion is required for percentage-return semivariance.

Protected indices 584–730 in the separate 256-contract panel were not accessed.
