# Pre-outcome freeze — duration of elevated-volatility spells → five-session forward RV

**Experiment ID:** `20261212-volatility-spell-duration-forward-rv`  
**Freeze timestamp:** 2026-12-12T09:15:09Z  
**Status:** committed before any forward-target values, model coefficients or forecast losses were computed.  
**Claim class:** exploratory forecast diagnostic only; not trading alpha or a causal claim.

## Candidate screen (at most three)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth/readiness | Chronological OOS | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Duration of an elevated own-contract volatility spell → next-five-session RV, conditional on HAR-RV levels | 2 | 2 | 2 | 1 | 2 | 1 | **10** | **Selected** |
| Lagged cross-category volatility spillovers (commodity/FX/equity → other MEXC categories) | 2 | 1 | 1 | 1 | 1 | 1 | 7 | Bypass: category-ready sample and non-synchronous category sessions weaken a clean broad test; prior same-category return diffusion is already rejected |
| Intraday price-duration / transaction intensity → forward RV | 2 | 2 | 0 | 0 | 0 | 1 | 5 | Infeasible: retained archive has daily OHLCV, not transaction timestamps or intraday price-change durations |

Scores are transparent research-priority judgments, not probabilities or estimates of alpha. No candidate outcomes were inspected during this screen.

## Literature and distinctness

- Ding, Kambouroudis & McMillan (2025), “Forecasting realised volatility using regime-switching models,” *International Review of Economics & Finance* 101, 104171, [doi:10.1016/j.iref.2025.104171](https://doi.org/10.1016/j.iref.2025.104171). This extends AR/HAR realised-volatility forecasts with nonlinear regime-switching methods; reported daily-horizon OOS gains are less decisive than the general in-sample fit gains.
- Turatti, Mendes & Mazzeu (2025), “Combining Volatility Forecasts of Duration-Dependent Markov-Switching Models,” *Journal of Forecasting* 44(4), 1195–1210, [doi:10.1002/for.3212](https://doi.org/10.1002/for.3212). The work explicitly studies duration dependence in volatility regimes and cautions that fixed-duration choices can be fragile or underperform simple benchmarks.
- Maheu & McCurdy (2000), “Volatility dynamics under duration-dependent mixing,” *Journal of Empirical Finance* 7(3–4), 345–372, [doi:10.1016/S0927-5398(00)00018-9](https://doi.org/10.1016/S0927-5398(00)00018-9). Provides an earlier duration-dependent volatility-state framework.

This test is not a full DDMS/HMM estimation. It is a single, predeclared daily OHLCV proxy for state duration. It is distinct from the completed HAR-RV test (which adds daily/weekly/monthly RV levels), volatility-of-volatility, drawdown depth, tail incidence, signed-shock asymmetry, open-gap and cross-sectional dispersion. The added variable is the age of the current past-only high-RV state, not another volatility level, volatility change, shock sign, cross-sectional statistic, or alternative HAR horizon. Do not tune the threshold/window or reinterpret a negative finding as an invitation to try parameter variants.

## Source and universe

- Exact source: MEXC Futures Actions run `48133793141`, artifact `16212166674`.
- Required archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Require ZIP CRC pass and matching source manifest/run ID before analysis.
- MEXC catalogue: 1,180 perpetual contracts in the captured single-list response.
- Exact active cross-margin cohort predicate: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty `symbol`; expected count **1,167**.
- Retain all eligible asset categories and all quote/settlement denominations. No category, ticker, price, volume, history-length or currency filter is applied to membership.
- Pre-outcome readiness audit: **149** contracts meet the frozen model sample rule (123 crypto, 25 unclassified, 1 commodity); all other eligible members remain in the catalogue but are `WARMUP_INSUFFICIENT` or otherwise not model-ready. The model-ready sample is 85,970 training rows and 159,132 OOS rows before model fitting. These figures are feature/readiness counts only; no forecast outcomes were calculated. Reconcile exact counts in the reproducible runner.
- This is a one-time current-catalogue survivor cohort, not a historically accepted point-in-time universe. Keep `source_acceptance=NOT_ESTABLISHED` and `historical_universe_acceptance=NOT_ESTABLISHED`.
- Do not access the separate protected 256-panel indices 584–730. Do not use funding; its settlement timestamp is not publication/availability time.

## Frozen definitions

For every eligible symbol, sort the retained UTC daily bars by timestamp. A daily close-to-close log return is valid only when the current bar timestamp is exactly 86,400 seconds after the preceding bar and both closes are positive:
`r_t = log(close_t / close_{t-1})`; `RV1_t = r_t^2`.

- `RV5_t`: mean of the latest five consecutive valid daily squared returns, including t.
- `RV22_t`: mean of the latest 22 consecutive valid daily squared returns, including t.
- Target `RV5_fwd,t`: sum of the next five daily squared returns, t+1 through t+5. All five observations must be present on consecutive UTC daily bars. Do not bridge gaps, fill or interpolate.
- At decision date t, calculate the 75th percentile of the **previous 126 consecutive valid RV5 observations**, t−126 through t−1. Current t is excluded from its own threshold. The high-volatility state is `RV5_t > q75_{t-126:t-1}`.
- `spell_age_t`: number of consecutive daily high-volatility states ending at t, including t. It is zero on a valid non-high day. State age becomes unavailable at a gap / invalid RV5 / unavailable threshold; after the gap it can restart only once 126 consecutive prior valid RV5 observations exist. Do not carry state across a missing day.
- Added predictor: `log1p(spell_age_t)`. No other feature, threshold, window, target or estimator variant is permitted in this experiment.

## Estimation and evaluation

Use the same chronological split as the existing HAR-RV multi-horizon experiment:

- Training decisions: 2021-01-21 through 2023-12-26 inclusive. The last training target ends no later than 2023-12-31 (five-session purge).
- OOS decisions: 2024-01-01 through 2026-12-03 inclusive.
- Eligible symbol: at least 100 complete training observations and at least 20 complete OOS observations after applying the frozen common feature/target readiness rules.
- Fit separate per-symbol OLS models on training data only:
  - Baseline: `log(RV5_fwd) ~ 1 + log(RV1) + log(RV5) + log(RV22)`.
  - Augmented: same baseline plus `log1p(spell_age)`.
- Use training residual exponential-smearing factors for the retransformation to positive RV forecasts. Use the same common rows and same target values for both models. Freeze any numeric clipping or singular-fit treatment in code/tests before evaluating the OOS outputs; disclose affected symbols rather than silently dropping them.
- Primary metric: QLIKE `y / forecast - log(y / forecast) - 1`; average symbols equally within each OOS date, then average dates equally.
- Uncertainty: 5,000 circular moving-block bootstrap replications of the OOS date-level paired augmented-minus-baseline loss difference, block length 7 dates, seed `20261212`.
- Disposition: `TEST_COMPLETED_ADVANCE` only if augmented mean QLIKE is lower and the 95% interval is wholly below zero; `TEST_COMPLETED_REJECT` if the interval is wholly above zero; otherwise `TEST_COMPLETED_INCONCLUSIVE`. Treat a result as forecast-only in all cases. Also report the estimated training spell-age coefficient and its sign; it does not override the forecast-loss criterion.

## Integrity and independent audit

1. Preserve all 1,167 eligible members in the universe-level reconciliation and report model-ready categories separately.
2. Verify each consumed candle member against its SHA-256 in `coverage.csv`; report zero-row, malformed/quarantined, leading/internal/trailing gaps and exclusions by reason. Never repair or silently omit malformed bars.
3. Compute each rolling feature only on consecutive valid observations. Test the 126-row strict lag, no-look-ahead, gap reset, spell-age increment/reset, five-forward-bar completeness, five-day training purge and common model sample.
4. Commit a primary analysis runner and deterministic tests. Commit a separate independent reproduction that does not import the primary feature/fit functions; independently rebuild the input cohort and reproduce counts, QLIKE means, paired loss difference and block-bootstrap interval.
5. If the freeze cannot be implemented exactly or a numeric condition is ambiguous, stop and document the limitation rather than weakening the rule or inspecting alternate outcomes.

## Boundaries

Offline analysis of this exact retained MEXC archive only. No new MEXC or other-venue requests, workflows, dispatches, captures, future data, funding predictors, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules or external automation changes. No change to the separately scheduled wake-up automation. No strategy-alpha claim is permitted from this forecast test.


## Pre-evaluation implementation lock — 2026-12-12

Before fitting either model or calculating any OOS forecast loss, the following implementation details are fixed:

- The source readiness recount applies the definitions above without changing any threshold, date, minimum sample rule or membership predicate. It confirms 149 model-eligible symbols (123 crypto, 25 unclassified, 1 commodity) and 159,132 OOS rows. The training-row estimate in the original pre-outcome paragraph is corrected from 85,970 to **85,870** after a full per-symbol replay; the original estimate was 100 too high. This is a count correction only, not a change to the frozen model or eligible cohort.
- Rolling 75th-percentile interpolation is linear (the standard pandas/NumPy linear quantile definition).
- Positive RV inputs and the forward target are floored at 1e-14 solely before taking logarithms. This is the same numerical floor used in the existing HAR-RV diagnostic; it does not change timestamps, sample eligibility, or the feature definitions.
- OLS is solved by numpy.linalg.lstsq(..., rcond=None). Rank and singular values are recorded per model; rank-deficient symbols are retained with the standard minimum-norm least-squares solution and explicitly reported, rather than silently removed.
- Forecast log-linear predictors are clipped to [-30, 10] before exponentiation, matching the existing HAR-RV implementation. The training-residual smearing factor is the training-sample mean of exp(residual); non-finite or non-positive smearing/forecasts are explicit errors, not silent row drops.
- Both models use exactly the same common training/OOS rows, including only rows with a finite predeclared spell age. Category labels reuse the existing HAR-RV classifier for descriptive coverage only and never affect membership or model eligibility.
- The bootstrap uses NumPy's default PCG64 generator via default_rng(20261212), samples circular seven-date blocks in chronological OOS-date order until each replication contains the original number of dates, truncates to that length, and takes the linear 2.5th/97.5th percentiles.

The exact archive SHA, ZIP CRC, run ID, source manifest, catalogue and coverage hashes, per-symbol candle hashes, and row-count reconciliation must pass before the primary fit. This implementation lock is committed before the OOS outputs are calculated.
