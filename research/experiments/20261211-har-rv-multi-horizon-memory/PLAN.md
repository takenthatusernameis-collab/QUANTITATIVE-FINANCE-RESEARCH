# Frozen diagnostic plan — HAR-RV multi-horizon volatility memory

**ID:** `MEXC-HAR-RV-MULTI-HORIZON-MEMORY-2026-12-11`  
**Design status:** exploratory freeze recorded before final model calculation; not preregistered before the session and therefore not confirmatory.  
**Data:** existing MEXC Futures archive only; no new market-data requests.

## Mechanism and prediction

Heterogeneous market participants operate at different volatility horizons. Daily, weekly and monthly realized-variance components may jointly forecast the next five sessions' realized variance better than a single trailing-20-session variance summary.

**Directional prediction:** adding daily, weekly and monthly log-RV components should reduce out-of-sample QLIKE relative to the single-horizon baseline.

## Cohort and sample

- Pinned source: Actions run `48133793141`, artifact `16212166674`.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Exact eligibility predicate: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol.
- 1,167 active cross-margin perpetuals; all categories, quote and settlement denominations retained.
- Training decisions: 2021-01-21 through 2023-12-26.
- OOS decisions: 2024-01-01 through 2026-12-03.
- Training end purged so each five-session target ends by 2023-12-31.
- A symbol requires at least 100 valid training observations and 20 OOS observations.
- Only contiguous daily bars are used. Missing bars are not filled.

## Variables and models

For each symbol and decision date t:
- `RV1_t = r_t^2`
- `RV5_t = mean(r^2 over t-4..t)`
- `RV22_t = mean(r^2 over t-21..t)`
- `RV20sum_t = sum(r^2 over t-19..t)`
- Target `RV5_fwd = sum(r^2 over t+1..t+5)`

Baseline, fitted separately per symbol on training data:
`log(RV5_fwd) = intercept + beta * log(RV20sum) + error`

Augmented HAR-RV:
`log(RV5_fwd) = intercept + b1*log(RV1) + b5*log(RV5) + b22*log(RV22) + error`

Forecasts use training residual smearing factors. Primary metric is QLIKE, averaged across eligible symbols within each OOS date, then equally across dates. Uncertainty is a 5,000-replication circular moving-block bootstrap over seven consecutive OOS decision dates, seed `20261211`.

## Exclusions and interpretation

- No funding features: funding settlement time is not publication time.
- No use of the protected 256-panel indices 584–730.
- No portfolio return or strategy-alpha claim.
- Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
- This result is an exploratory forecasting diagnostic. A design documented in the same session is not an untouched confirmatory preregistration.
