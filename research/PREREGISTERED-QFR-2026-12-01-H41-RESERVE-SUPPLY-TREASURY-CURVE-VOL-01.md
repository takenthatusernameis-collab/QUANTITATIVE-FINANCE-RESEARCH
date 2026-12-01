# Preregistration — first-release reserve contraction and Treasury yield-curve volatility

**Hypothesis ID:** QFR-2026-12-01-H41-RESERVE-SUPPLY-TREASURY-CURVE-VOL-01

**Preregistration frozen (UTC):** 2026-12-01T00:07:04Z

**Timebox start (UTC):** 2026-12-01T00:07:04Z

**Difficulty:** MEDIUM

**Difficulty rationale:** The feature has a completed 465-observation ALFRED initial-release preflight and a reconciled official H.4.1 release-date crosswalk. The target uses an already reachable official Treasury XML source, but four maturities must be revalidated together and aligned to the weekly feature with conservative session timing. The experiment requires a new forecast target, chronological non-overlapping samples, deterministic OLS and dependence-aware inference. It is a moderate source-combination and forecasting task, not a new data architecture.

**Maximum substantive cycles:** 4

**Implementation deadline (UTC):** 2026-12-03T00:07:04Z

**Final research conclusion deadline (UTC):** 2026-12-06T00:07:04Z

**Expiry rule:** The earlier of four substantive cycles or the stated calendar deadline governs. If the source or implementation remains unresolved at expiry, close as INCONCLUSIVE/INFEASIBLE; never infer a performance NO-GO from missing data or runner failure. Do not extend automatically, reset the clock, alter the frozen specification or reuse the test sample for tuning.

## Question and mechanism

Does a contraction in first-release weekly average reserve balances predict higher realized volatility across the U.S. Treasury par-yield curve over the next five trading sessions, beyond recent yield-curve realized variance?

The feature is the negative percentage change in the weekly average of reserve balances with Federal Reserve Banks:

\[
\text{reserve contraction}_t=-100\left(\frac{WRESBAL_t}{WRESBAL_{t-1}}-1\right).
\]

A positive value therefore denotes a contraction. The target is the mean, over the next five Treasury yield-curve observations, of the cross-maturity mean squared daily yield change across the 2-, 5-, 10- and 30-year constant-maturity par yields, measured in basis points squared.

The economic intuition is that a reduction in aggregate bank reserve liquidity may reduce the capacity of intermediaries to warehouse duration and absorb shocks, increasing the variability of yields across maturities. The directional forecast is positive: larger reserve contractions should be associated with higher subsequent cross-maturity yield variance. This is a predictive association, not a causal claim.

## Novelty boundary

Reserve supply, repo-market stress and Treasury yield volatility are established research areas. Copeland, Duffie and Yang document that reserve declines were associated with repo-rate distortions and intraday payment stress ([Reserves Were Not So Ample After All, QJE 2025](https://www.nber.org/papers/w29090)). Cordes and Infante study how reserves and Treasury issuance affect repo-rate sensitivity ([Federal Reserve, 12 February 2025](https://www.federalreserve.gov/econres/notes/feds-notes/repo-rate-sensitivity-to-treasury-issuance-and-quantitative-tightening-20250212.html)). Arnold and Vrugt find that monetary-policy uncertainty predicts Treasury bond volatility ([Treasury Bond Volatility and Uncertainty about Monetary Policy, 2010](https://doi.org/10.1111/j.1540-6288.2010.00267.x)); BIS research examines liquidity-state dependence in monetary-policy transmission to Treasury yields ([BIS Working Paper 1289, 9 September 2025](https://www.bis.org/publications/working-paper-1289-liquidity-state-dependence-monetary-policy-transmission)).

The distinct test is the incremental, short-horizon out-of-sample forecast value of a first-release weekly reserve-contraction feature for cross-maturity Treasury par-yield realized variance, conditional on a frozen HAR-style variance baseline. It is not a claim that reserve effects, yield volatility or liquidity channels are new. The parked H.4.1-to-SOFR-percentile-dispersion idea is not being retuned: this experiment uses a different market target and does not reuse the prior SOFR target history. The earlier term-spread/industry experiment used Treasury yields as a predictor, not this Treasury yield-variance target; factory-wide multiple-testing and source reuse remain limitations.

## Frozen source snapshot and acceptance

### H.4.1 feature

- Official release crosswalk: reports/generated/h41-reserve-source-preflight/46347784441/preflight.json
- Crosswalk Git blob SHA: 83a815f5c46d79a63ab7ff7fb4609294e17deb2b
- ALFRED initial-release preflight: reports/generated/h41-alfred-initial-release-preflight/46384223298/preflight.json
- ALFRED preflight Git blob SHA: 24e4a21018d5f537981e94648da8c827ee90fb8b
- ALFRED initial-release data-file SHA-256: 8b6f51125628c7697e5854299d8613496de6fab00b170898a5ed68a679605927
- ALFRED README SHA-256: 4a3338af6b1335d1d95cacfe34bf43477db8d9e368428326533617b6c1ccbc44
- Series: WRESBAL, Observations, Initial Release Only
- Frozen observation cutoff: 2026-11-30
- Expected crosswalk: 465 weekly observations, 2018-01-03 through 2026-11-25; the prior preflight found 465/465 initial-release rows, no missing/duplicate/invalid/unknown-unit values, and 465 exact matches to the current official archive after unit normalization.

The preflight marked the feature PROVISIONAL_ACCEPTED at date-level only. Five ALFRED/official release-date discrepancies were retained; effective release date is the later of the official H.4.1 page date and ALFRED realtime_start_date. The feature is a weekly average of daily figures, not a Wednesday point-in-time reserve stock.

### Treasury target

Use the official U.S. Treasury daily par-yield-curve XML endpoint, for calendar years 2018–2026, and the fields BC_2YEAR, BC_5YEAR, BC_10YEAR and BC_30YEAR. Freeze the sample cutoff at 2026-11-30. Fetch each year independently, record its URL and SHA-256, reject duplicate dates, and require complete values for all four maturities. Do not interpolate, forward-fill, substitute another maturity or silently drop a missing value inside a forecast window.

The Treasury XML source previously provided a complete daily 2Y/10Y history for the term-spread study, but that does not establish 5Y/30Y coverage. The admitted workflow must verify all four fields, coverage and freshness before running the model. The target is an official par-yield-curve estimate, not a tradable futures return. The historical Treasury archive is a current snapshot; an immutable first-publication/revision archive for every target observation has not been established. Therefore even a successful result remains PROVISIONAL.

### Conservative timing

1. For each H.4.1 observation, calculate effective_release_date = max(official_h41_release_date, ALFRED_realtime_start_date).
2. Because most historical H.4.1 pages do not establish an intraday publication time, set the signal session to the first Treasury yield-curve observation date strictly after the effective release date. This gives at least one full Treasury session after the date-only release information.
3. Forecast at the end of that signal session. Do not use the signal-session yield change in the baseline. The baseline history ends on the preceding Treasury observation date.
4. The target comprises the next five Treasury yield-curve observation dates strictly after the signal session. All five must be present.
5. The feature is the change between consecutive first-release weekly average WRESBAL observations, scaled by the prior observation. Exclude a feature if the prior value is non-positive or the gap between weekly observation dates exceeds 14 calendar days.
6. Keep target windows non-overlapping. If a candidate target window intersects the previously retained target window, exclude the later candidate and record the reason.

## Frozen model and evaluation

For each eligible weekly signal:

- Daily cross-maturity variance is the arithmetic mean of the four squared daily yield changes, with each change converted from percentage points to basis points.
- Target: log of the mean daily cross-maturity variance across the next five Treasury sessions.
- Baseline predictors: log of trailing five-session mean daily cross-maturity variance and log of trailing 22-session mean daily cross-maturity variance, both ending on the last Treasury observation strictly before the signal session.
- Augmented model: the same two baseline predictors plus the current reserve-contraction percentage. No other feature is allowed.
- Fit ordinary least squares with an intercept. Standardize predictors using training-partition means and population standard deviations only; apply unchanged statistics to validation and test. Reject constant or rank-deficient designs.
- Sort samples by signal session. Use chronological 60% train / 20% validation / 20% test boundaries based on the eligible-row count. Purge one weekly observation immediately before each validation/test boundary. Require at least 200 train, 60 validation and 60 test observations.
- Fit once on train only. Do not refit on validation or test and do not select parameters using either partition.
- Report RMSE and MAE for baseline and augmented models on validation and test. RMSE improvement is (baseline_RMSE - augmented_RMSE) / baseline_RMSE.
- On the test partition, compute paired squared-error improvement baseline_error² - augmented_error². Estimate its 95% percentile interval with 2,000 moving-block bootstrap replications, block length four weekly observations, NumPy seed 20261201.
- Report the standardized reserve-contraction coefficient. Its preregistered directional expectation is strictly positive.

Frozen support criteria (all must pass):

1. Validation RMSE improvement at least 1.0%.
2. Test RMSE improvement at least 1.0%.
3. Lower bound of the paired test-loss 95% block-bootstrap interval strictly above zero.
4. Standardized reserve-contraction coefficient strictly positive.
5. All minimum sample counts satisfied.

If the source snapshot is complete and the model runs but one or more criteria fail, disposition is REJECTED under this frozen forecasting specification. Do not retune, change maturities, change windows, alter the target, add features, change the sample cutoff or reuse the test sample. A materially different question requires a new hypothesis ID and timebox.

## Interpretation and limitations

- The WRESBAL feature is a weekly average of daily reserve balances, not a point-in-time Wednesday balance.
- Historical H.4.1 and ALFRED release dates are date-only for most observations. The first subsequent Treasury session is a conservative availability rule, not proof of an exact historical publication timestamp.
- The Treasury par-yield archive is a current snapshot; historical target revisions cannot be ruled out.
- Treasury par yields are fitted constant-maturity estimates, not executable market prices.
- The forecast test uses one U.S. sovereign yield curve and is not an asset-universe or cross-venue trading study.
- The previous Treasury source study used some of the same raw yield observations as a predictor. This experiment has a new target, but the source is not an independent data family; account for this in any later synthesis.
- A forecast improvement is not causal evidence, strategy PnL, an execution-cost-adjusted trading edge or permission for live use.

## Reproducibility and expiry

Persist the source manifests and hashes, per-year Treasury hashes, derived source panel, yield-curve panel, eligible forecast rows, exclusions, result manifest, split dates/counts, coefficients, metrics, bootstrap seed/settings and run/commit IDs. If the H.4.1 initial-release bytes or pinned crosswalk differ, do not silently refresh them. If all source requests execute but the source-quality gates fail, record execution_status=COMPLETED, source_acceptance=NOT_ACCEPTED, backtest_status=NOT_RUN. A network, parser or runtime error is execution_status=ERROR and must fail the workflow. Preserve both outcomes without misclassifying data failure as a performance NO-GO.
