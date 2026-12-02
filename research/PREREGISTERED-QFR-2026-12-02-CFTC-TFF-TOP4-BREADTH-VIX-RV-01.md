# Preregistration — CFTC TFF concentration breadth and VIX realized variance

**Hypothesis ID:** QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01

**Preregistration frozen (UTC):** 2026-12-02T00:27:41Z

**Timebox start (UTC):** 2026-12-02T00:27:41Z

**Difficulty:** MEDIUM

**Difficulty rationale:** The source panel combines 32,931 CFTC rows across changing contract markets, a per-market 156-report rolling threshold, explicit consolidated/constituent mapping, a weekly availability lag and a daily VIX target. The preflight is complete, but feature construction, point-in-time alignment, overlapping-window checks, frozen OLS estimation and independent forecast-row reconciliation require a moderate implementation and validation effort.

**Maximum substantive cycles:** 4

**Implementation deadline (UTC):** 2026-12-04T00:27:41Z

**Final research conclusion deadline (UTC):** 2026-12-07T00:27:41Z

**Expiry rule:** The earlier of four substantive cycles or the stated calendar deadline governs. If the source hashes, alignment, minimum samples or implementation remain unresolved at expiry, close as INCONCLUSIVE/INFEASIBLE; never infer a performance NO-GO from missing data or runner failure. Do not extend automatically, reset the clock, alter the frozen specification or reuse the test sample for tuning.

## Question and mechanism

Does the cross-market breadth of unusually high top-four gross position concentration in the CFTC Traders in Financial Futures (TFF), Futures Only panel add information about the next five-session realized variance of the VIX index beyond a HAR-RV(1,5,22) baseline?

For each eligible contract market and report date, compare current gross top-four long and short concentration ratios with separate 90th-percentile thresholds computed from the prior 156 valid weekly reports for that same contract market. The current report is excluded from its own threshold window. A market is flagged if either current gross-long concentration exceeds its own prior long threshold or current gross-short concentration exceeds its own prior short threshold. The feature is the fraction of mature eligible markets flagged on that report date.

The directional forecast is positive: broader simultaneous extremes in top-four concentration across financial futures markets should be associated with higher subsequent VIX-index realized variance. This is a predictive association, not a causal claim. The VIX target is volatility-of-volatility proxy behavior, not S&P 500 realized variance.

## Novelty boundary

COT positioning and futures volatility are established research topics. Wang (2002) studies trader-type net-position shocks and volatility in six currency futures markets ([Journal of Futures Markets](https://doi.org/10.1002/fut.10021)). Cheng, Kirilenko and Xiong (2015) study COT trader positions and risk flows in commodity futures in response to VIX shocks ([Review of Finance](https://doi.org/10.1093/rof/rfu043)). Du, Patel and Wijesekera (2026) study FCM clearing-service concentration and commodity-futures market microstructure ([Journal of Futures Markets](https://doi.org/10.1002/fut.70116)). Existing VIX forecasting work includes HAR-type volatility forecasts and market-variable augmentation.

The scoped literature search did not surface an equivalent test of the **cross-market breadth of per-market top-four gross concentration extremes in the TFF Futures Only panel as an incremental predictor of five-session VIX-index realized variance beyond HAR-RV(1,5,22)**. This is a narrow candidate distinction, not a claim that concentration, COT positioning, volatility spillovers or VIX forecasting are new. The source candidate's earlier novelty screen remains provisional; the experiment must be treated as exploratory and any later synthesis must account for multiple related factory hypotheses.

## Frozen source snapshot and acceptance

### CFTC TFF feature

- Official CFTC public reporting dataset: gpe5-46if, Traders in Financial Futures, Futures Only.
- Pinned source-preflight manifest: reports/generated/cftc-tff-concentration-vix-source-preflight/46777107042/preflight.json.
- Manifest Git blob SHA: 8071c0424ec120ecb5bff2c0a2ff561ce0385ea3.
- Source-preflight implementation Git blob SHA: ab3522a4899938b3e59fbfc58a4acca8da0706ab.
- Preflight source commit: d591c3b1e6c06e6f3c2770e162e8c6c5f33cd83f.
- Frozen CFTC API response SHA-256: d8630a18361c7a009f090e9f3bb5f01ba6d6d98f7ccc316676ae52968d721077.
- Frozen CFTC API response: 32,931 valid rows; zero duplicate report-date/contract keys; zero missing top-four concentration values; concentration range 3.9%–100%.
- Study period: 2010-07-20 through 2024-12-31. The 2024 cutoff excludes the later 2025 reporting interruption and announced 2026 semiweekly publication transition.
- The source preflight verified 17 annual text archives and sampled official text links for 2010, 2015, 2018, 2019, 2023 and 2024. The backtest uses the pinned public API response, not an inferred reconstruction of first-release archive vintages.
- After excluding target-linked VIX futures and dropping only explicitly mapped constituents when their consolidated contract is present, the mature universe contains 91 unique contract markets. The audit removed 755 VIX-linked rows and 2,988 constituent rows; 6,084 shared commodity-code groups were retained as distinct contract-market identities rather than incorrectly deduplicated.
- 574 report dates meet the 156-prior-valid-report warm-up and at-least-10-mature-markets requirement. The preflight median mature panel is 30 markets (minimum 23, maximum 44).

### VIX target

- Official Cboe VIX daily history CSV: https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv.
- Frozen SHA-256: acccc015bd21c0e497543fa9c0707a65a08fbc1165463ea63fdb9c9d50cd699e.
- 3,657 unique valid daily closes, 2010-07-20 through 2024-12-31; zero duplicate dates and zero invalid rows in the pinned snapshot.
- The CSV does not provide an immutable revision log or exact historical close timestamp/time-zone metadata.

### Availability and sample alignment

1. CFTC positions are as of the report date, normally Tuesday, and the CFTC's usual release is Friday at 3:30 p.m. Eastern Time; federal holidays and historical interruptions can delay publication.
2. Use a deliberately conservative assumed availability date equal to report date plus eight calendar days. This is an inferred lag, not a verified historical release-date archive. The first target return begins strictly after the last VIX close on or before that assumed availability date.
3. At the assumed availability date, construct the baseline from the latest 1-, 5- and 22-session squared VIX close-to-close log returns ending on or before that date.
4. The target is the mean of the next five squared daily VIX close-to-close log returns. The target is the logarithm of that mean.
5. Require five complete forward returns and 22 complete baseline returns. Reject missing values; do not fill, interpolate or silently substitute.
6. Retained five-session target windows must not overlap. If a candidate window overlaps a previously retained window, exclude the later origin and record the reason.
7. The frozen preflight expects 571 complete post-lag origins after the 156-report warm-up. On the pinned VIX calendar, 73 later origins overlap a previously retained five-session target window and are excluded; three other mature dates have incomplete forward windows. The final model sample is 498 non-overlapping origins. See pre-backtest amendment A1 below.

## Frozen model and evaluation

For each eligible weekly report origin:

- **Feature:** fraction of mature eligible contract markets where either gross top-four long or gross top-four short concentration exceeds its own rolling 156-valid-report 90th percentile. Compute the two thresholds separately, use NumPy's linear quantile method, exclude the current report from the lookback and use no future observation.
- **Target:** log of the mean squared daily VIX close-to-close log return over the next five VIX sessions.
- **Baseline:** ordinary least squares HAR-RV(1,5,22) using log lag-1 squared return, log trailing five-session mean squared return and log trailing 22-session mean squared return.
- **Augmented:** the same three baseline predictors plus the current concentration-breadth fraction. No other feature is allowed.
- Fit OLS with an intercept. Standardize predictors using training-partition means and population standard deviations only; apply unchanged statistics to validation and test. Reject constant predictors or rank-deficient designs.
- Sort samples chronologically by report date. Use 60% train / 20% validation / 20% test boundaries based on eligible-row count. Purge one weekly observation immediately before each validation/test boundary.
- Require at least 200 train, 60 validation and 60 test observations.
- Fit once on train only. Do not refit on validation or test and do not select parameters using either partition.
- Report RMSE and MAE for baseline and augmented models on train, validation and test. RMSE improvement is (baseline RMSE - augmented RMSE) / baseline RMSE.
- On the test partition, compute paired squared-error improvement as baseline squared error minus augmented squared error. Estimate its 95% percentile interval with 2,000 moving-block bootstrap replications, block length four weekly observations, NumPy seed 20261202.
- Report the standardized concentration-breadth coefficient. Its preregistered directional expectation is strictly positive.

Frozen support criteria (all must pass):

1. Validation RMSE improvement at least 1.0%.
2. Test RMSE improvement at least 1.0%.
3. Lower bound of the paired test-loss 95% block-bootstrap interval strictly above zero.
4. Standardized concentration-breadth coefficient strictly positive.
5. All minimum sample counts satisfied.

If the pinned source snapshot is complete and the model runs but one or more criteria fail, disposition is REJECTED under this frozen forecasting specification. Do not retune, change thresholds/lookbacks, alter the target, add features, change the sample cutoff or reuse the test sample. A materially different question requires a new hypothesis ID and timebox.

## Pre-backtest amendment A1 — non-overlapping target-window reconciliation

**Amendment frozen (UTC):** 2026-12-02T00:32:57Z

The first admitted-code execution, [run #46779620761](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46779620761), passed the deterministic hypothesis tests and reproduced all 574 mature feature dates, 571 complete post-lag five-session origins and the pinned source snapshots. It did **not** execute the model: no forecast predictions, validation/test metrics or bootstrap results were produced or inspected. Its completed result manifest recorded an alignment-gate failure because the implementation incorrectly required the post-overlap model sample to equal the 571 complete origins.

The frozen non-overlap rule correctly excludes later forecast origins when the five-session VIX target window intersects a previously retained target window. On the pinned VIX trading calendar, this removes 73 of the 571 otherwise complete origins; three additional mature report dates have incomplete forward windows. The resulting final model sample is therefore **498 non-overlapping origins**, not 571. This is a calendar-alignment clarification required to preserve the already-preregistered non-overlap rule; it does not change the hypothesis, feature, target, forecast horizon, source snapshot, model, chronological split, support thresholds or bootstrap procedure. No model result was available when this amendment was made.

The amended exact alignment gate is: 574 mature feature dates; 571 complete post-lag origins before overlap filtering; 73 later overlapping origins excluded; 3 incomplete forward windows; 498 retained non-overlapping model origins. With the frozen chronological 60/20/20 boundaries and one observation purged at each boundary, the expected train/validation/test counts are **297/99/100**, with two purged observations. All original minimum-count and five support criteria remain unchanged. A mismatch in these counts is an alignment failure, not a performance rejection.

The source itself remains PROVISIONAL_ACCEPTED under the final source-preflight manifest. The diagnostic run's NOT_ACCEPTED field reflected the implementation's over-strict sample-count gate, not a changed CFTC or Cboe source snapshot. The implementation now reports source acceptance separately from sample-alignment acceptance.

## Interpretation and limitations

- Evidence tier is PROVISIONAL: current CFTC history is not a complete immutable first-release-vintage archive, and CFTC does not publish an exhaustive historical release-date list.
- The eight-calendar-day lag is conservative but inferred. Known 2013, 2018–2019 and 2023 interruptions and documented correction dates are excluded, but public notices may not enumerate every historical delay or correction.
- Cboe's historical VIX CSV has no immutable revision log and does not encode an exact historical close timestamp/time zone.
- Top-four concentration ratios are aggregate shares; they do not identify traders, common funds, coordinated activity or causal influence.
- The target is realized variance of changes in the VIX index (a volatility-of-volatility proxy), not S&P 500 realized variance or a tradable return.
- A forecast improvement is not causal evidence, strategy PnL, an execution-cost-adjusted trading edge or permission for live use.

## Reproducibility and expiry

Persist the source manifest and hashes, source-panel and market-level feature rows, daily VIX panel, eligible forecast rows, exclusions, result manifest, split dates/counts, coefficients, metrics, bootstrap seed/settings and run/commit IDs. If a pinned source hash or contract-market alignment changes, do not silently refresh it. If source requests execute but frozen source-quality gates fail, record execution_status=COMPLETED, source_acceptance=NOT_ACCEPTED, backtest_status=NOT_RUN. A network, parser or runtime error is execution_status=ERROR and must fail the workflow. Preserve both outcomes without misclassifying data failure as a performance NO-GO.
