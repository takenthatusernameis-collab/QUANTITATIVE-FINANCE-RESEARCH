# Preregistered hypothesis — SOFR volume anomaly and EFFR-SOFR basis volatility

**Hypothesis ID:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Status:** CLOSED — INCONCLUSIVE under the frozen forecasting criteria; evidence tier PROVISIONAL  
**Evidence tier ceiling:** PROVISIONAL  
**Source preflight:** [cycle 1 #46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381); [cycle 2 #46906956934](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934)  
**Accepted source manifest:** `reports/generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json`

## 1. Frozen research question

Does an unusual daily change in the **quantity of secured overnight repo activity** contain incremental information about the next five business-day changes in the **secured/unsecured overnight funding basis** (`SOFR-EFFR)), beyond the basis' own recent realized-variance dynamics?

The falsifiable directional prediction is that larger absolute SOFR transaction-volume anomalies are associated with higher subsequent five-change realized variance in the EFFR-SOFR basis, after controlling for HAR-RV(1,5,22).

This is a forecast hypothesis, not a causal claim, trading strategy, PnL test or authorization for live use.

## 2. Material distinction and related-hypothesis disclosure

This is materially distinct from the completed OFR collateral-rate-wedge → SOFR tail-dispersion experiment:
- Proposed information mechanism: **transaction quantity / volume anomaly**, not a collateral-class rate-price wedge.
- Target: **future secured/unsecured EFFR-SOFR basis variance**, not within-SOFR percentile-tail dispersion.
- Model: one predeclared volume-anomaly feature added to a frozen HAR-RV baseline.

The hypotheses are related within the repo/funding complex. Disclose the family in all reporting and do not present the studies as independent discoveries. This is not a parameter variation of the earlier model.

Adjacent literature is acknowledged: Shapir and David-Pur (2023), *Shedding light on the dynamics of the secured overnight financing rate*, examines SOFR-EFFR and SOFR-IOER spreads and drivers (https://doi.org/10.1111/irfi.12439); Krishnamurthy, Nagel and Orlov (2014), *Sizing Up Repo*, studies repo-volume contractions and repo-market runs using crisis-era repo data (https://doi.org/10.1111/jofi.12168). The narrow contribution being tested is incremental forecasting content of a same-weekday-normalized SOFR volume anomaly for future EFFR-SOFR basis variance. Do not claim the broader mechanism is novel.

## 3. Frozen sources and evidence limitations

Official NY Fed sources:
- SOFR: https://www.newyorkfed.org/markets/reference-rates/sofr
- EFFR: https://www.newyorkfed.org/markets/reference-rates/effr
- Publication/revision policy: https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates
- Markets Data API: https://markets.newyorkfed.org/static/docs/markets-api.html
- SOFR endpoint: https://markets.newyorkfed.org/api/rates/secured/sofr/search.json
- EFFR endpoint: https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json

Source preflight accepted 2,164 SOFR rows, 2,176 EFFR rows, 2,164 paired dates (99.4485% of the union), 100% positive SOFR-volume coverage and 406 non-overlapping candidate forecast origins. The exact raw SOFR and EFFR response hashes are recorded in the source manifest and must match exactly in the empirical run.

**Critical limitation:** the historical Markets API is a current snapshot, not an immutable first-publication archive. The NY Fed says SOFR summary statistics are updated on a lagged quarterly basis and may differ from the original publication. The feature uses the SOFR volume summary statistic, so retrospective revisions can create information that was not available at the historical forecast time. The EFFR/SOFR rates may also be revised on the same day. The one-business-day post-publication buffer handles the same-day revision window but cannot remove the quarterly historical-vintage issue.

Therefore:
- The experiment is explicitly **PROVISIONAL and retrospective**.
- Do not call it a genuinely point-in-time, real-time, deployable or independently validated forecasting system.
- A positive result is exploratory only. Any real-time or deployment claim requires an authoritative first-release archive or prospective immutable capture and independent confirmation.
- Do not impute missing data. Any changed source hash blocks the empirical run until a new source review is recorded.

## 4. Frozen feature and target construction

### Feature

For each SOFR effective date `t`, let `V_t` be the NY Fed `volumeInBillions` value. Define:

```text
A_t = abs(log(V_t) - median(log(V_t,k) for k = 1..26))
```

Here `V_t,k` is the k-th previous SOFR observation with the same weekday as `t`, ordered from most recent to oldest. The reference set excludes `t` and all future observations. All 26 values must be finite and positive. No alternative lookback, normalization, clipping or winsorization is permitted.

### Publication and availability

- SOFR is published at approximately 08:00 ET for the prior business-day value date.
- EFFR is published at approximately 09:00 ET for the prior business day.
- The NY Fed may republish affected SOFR/EFFR rates and summary statistics around 14:30 ET on the same day.
- For feature date `t`, define publication date as the next SOFR publication-calendar date and feature-availability date as one further SOFR publication-calendar date after that. This imposes a full business-day buffer after the same-day revision window.
- At the feature-availability time, the latest fully paired EFFR-SOFR basis observation used for the baseline ends at `t`; EFFR for the intervening publication date is not yet available at 08:00 ET.
- All six target effective dates must be strictly later than feature availability.

### Target

Let `B_d = 100 * (SOFR_d - EFFR_d)` in basis points for dates where both reference rates exist. For six consecutive paired effective dates `d_0,...,d_5`, define:

```text
RV5_t = sum((B[d_j] - B[d_(j-1)])^2 for j = 1..5)
```

The model target is `y_t = log(1 + RV5_t)`. The five daily basis changes must be consecutive in the SOFR publication calendar and strictly future relative to feature availability. No missing date may be bridged.

### Baseline predictors

Using only fully available basis changes through SOFR feature date `t`:
- `X1 = log(1 + RV1_t)`
- `X5 = log(1 + trailing_RV5_t / 5)`
- `X22 = log(1 + trailing_RV22_t / 22)`

Each trailing RV is the sum of squared daily changes in `B_d` over the stated number of consecutive paired observations. The augmented model adds only `A_t`.

## 5. Frozen model and evaluation

- Baseline: OLS with intercept using `X1`, `X5` and `X22`.
- Augmented: same OLS specification plus `A_t`.
- Standardize each predictor using training-sample mean and standard deviation only. Apply those frozen transformations to validation and test.
- No hyperparameter search, feature selection, alternative lookbacks, alternative models, threshold search or post-result modification.
- Primary metric: RMSE of (y_t=log(1+RV^{(5)}_t)). Secondary metric: MAE of the same target.
- Compare baseline and augmented models on identical observations.
- Use chronological 60% / 20% / 20% splits of the 406 non-overlapping forecast origins. Purge one forecast origin between train/validation and validation/test so target-return intervals do not share an endpoint across partitions.
- Minimum samples: at least 180 train, 60 validation and 60 test origins. If the accepted source snapshot yields fewer, stop as INCONCLUSIVE; do not relax the split.
- On the untouched test partition, run 2,000 circular moving-block bootstrap replications of paired squared-error improvement (baseline squared error minus augmented squared error), block length 5 forecast origins, seed `20261202`. Report the percentile 95% confidence interval.
- Report chronological dates, counts, coefficients, standardization values, RMSE/MAE, bootstrap interval, raw-source hashes and all exclusions.

## 6. Frozen promotion criteria

A **PROVISIONAL_FORECAST_PROMOTION** requires all of the following:
1. Source hashes match the accepted cycle-2 source manifest exactly; all source, alignment, non-overlap and sample-size gates pass.
2. Training, validation and test meet the minimum counts above.
3. The standardized training coefficient on (A_t) is strictly positive.
4. Validation RMSE improvement is at least 1.0% versus baseline.
5. Test RMSE improvement is at least 1.0% versus baseline.
6. The lower bound of the paired test MSE-improvement bootstrap 95% interval is strictly greater than zero.
7. No look-ahead, target overlap, date bridging, source substitution or holdout contamination is found.

Disposition:
- **NO-GO** for this frozen forecast hypothesis if the augmented test RMSE is at least 1% worse than baseline and the training volume coefficient is non-positive.
- **INCONCLUSIVE** if point estimates are positive but any promotion criterion fails, the confidence interval crosses zero, or sample/source integrity is unresolved.
- **PROVISIONAL_FORECAST_PROMOTION** only if every criterion passes. This is not a trading strategy or deployment approval; the current-vintage source limitation remains binding.

## 7. Implementation acceptance criteria

Before the empirical run:
- Implement deterministic source-hash validation against the accepted source manifest.
- Implement the frozen feature, strict publication/availability mapping, target, baseline and augmented OLS models.
- Add deterministic tests for all temporal, missing-data, non-overlap, standardization, split/purge, OLS, prediction and bootstrap invariants.
- Run a synthetic end-to-end test that cannot access the network and verifies the complete evaluation pipeline.
- The implementation is accepted only when the full repository admission guard and all model-specific tests pass, source hashes are checked, and the synthetic pipeline meets the preregistered assertions.
- Only after this acceptance may the real-data workflow inspect validation/test results.

## 8. Mandatory difficulty-adjusted timebox

Preregistration frozen (UTC): 2026-12-02T14:49:01Z  
Difficulty: MEDIUM  
Difficulty rationale: Two official reference-rate series, conservative event-time alignment, non-overlapping forward variance construction, chronological purged evaluation, paired block bootstrap and a source-vintage ceiling require more than a simple single-series model but use an already accepted public API and a small frozen OLS specification.  
Timebox start (UTC): 2026-12-02T14:49:01Z  
Maximum substantive cycles: 4  
Implementation deadline (UTC): 2026-12-05T14:49:01Z  
Final research conclusion deadline (UTC): 2026-12-07T14:49:01Z  
Expiry rule: At the earlier of the four-cycle cap or hard deadline, close unresolved implementation/execution as INCONCLUSIVE/INFEASIBLE; never infer a performance NO-GO from elapsed time. No automatic extension or silent reset.

Cycle plan:
- Cycle 1: complete implementation and deterministic/synthetic acceptance.
- Cycle 2: exact-SHA empirical run and evidence persistence.
- Cycle 3: independent metric, temporal-alignment and leakage audit.
- Cycle 4: final disposition, documentation and ranking update.

## 9. Stop rules

- Any raw-source hash mismatch blocks the empirical run and requires a new source review.
- Any target date on/before feature availability, non-consecutive target interval, missing value imputation, overlapping target return, or split leakage blocks promotion.
- Do not change the feature, target, lag, split, model or acceptance criteria after observing validation/test results. A material change requires a new hypothesis ID and timebox.
- No trading costs or PnL are applicable because this is a forecast-only experiment. Do not manufacture a strategy to convert a forecast result into a daily KPI.


## 10. Final disposition — 2026-12-02

**CLOSED — INCONCLUSIVE; evidence tier PROVISIONAL.** The exact-source run [#46909164953](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953) passed deterministic tests and network-free synthetic implementation acceptance, matched both raw-source hashes to the accepted cycle-2 manifest, completed the frozen empirical forecast and persisted the metadata-only result plus 30-day raw artifact [#15619144769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953/artifacts/15619144769).

Independent recalculation from the raw artifact reproduced 2,164 SOFR rows, 2,176 EFFR rows, 2,164 paired dates, 406 non-overlapping forecast origins, the 243/80/81 chronological split, both purges, zero cross-partition target-return overlap, all OLS predictions/metrics and the seeded 2,000-replication circular block bootstrap.

Validation RMSE improvement was -1.0085%; test RMSE improvement was -1.5969%. The standardized training volume coefficient was +0.081133. The paired test MSE-improvement 95% bootstrap interval was [-0.080063, -0.027243]. The augmented model therefore underperformed on validation and test, but the frozen NO-GO conjunction requires a non-positive training coefficient as well as at least 1% worse test RMSE. Because the coefficient is positive, the correct frozen outcome is INCONCLUSIVE. No criterion was altered after observing results.

The NY Fed current-vintage API does not provide immutable historical first-release volume observations; quarterly revisions keep the evidence tier PROVISIONAL. This is a retrospective forecast-only result, not a causal finding, trading edge, PnL result or deployment approval. The hypothesis is related to the OFR collateral-wedge → SOFR tail-dispersion study and must not be represented as an independent discovery. No retuning or rerun under this identity is permitted.

See [the final session audit](../reports/sessions/2026-12-02/2026-12-02T150248Z_session-sofr-volume-basis-final-disposition.md) and [persisted forecast result](../reports/generated/sofr-volume-basis-forecast/46909164953/forecast.json).
