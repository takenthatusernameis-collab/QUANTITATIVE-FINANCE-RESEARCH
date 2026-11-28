# Preregistered research: Treasury auction demand and subsequent yield volatility

Hypothesis ID: QFR-2026-11-28-TREASURY-AUCTION-DEMAND-YIELD-VOL-01
Preregistration frozen (UTC): 2026-11-28T13:11:46Z
Difficulty: MEDIUM
Difficulty rationale: The study joins two independent public datasets, requires maturity-level identifier reconciliation and event-time alignment, and uses a purged chronological panel forecast with date-clustered inference. It is technically bounded and uses no paid data or credentials.
Timebox start (UTC): 2026-11-28T13:11:46Z
Maximum substantive cycles: 4
Implementation deadline (UTC): 2026-11-30T13:11:46Z
Final research conclusion deadline (UTC): 2026-12-03T13:11:46Z
Expiry rule: At the hard deadline, publish the strongest defensible result. If source acceptance, implementation, or valid empirical execution remains unresolved, close as INCONCLUSIVE/INFEASIBLE. Do not extend the clock, weaken gates, or infer a performance NO-GO from missing data.

## Research question and mechanism

Does unusually weak demand at nominal coupon-security auctions predict higher realized volatility in the corresponding constant-maturity Treasury yield over the following five business days, beyond recent yield volatility?

The economic mechanism is auction absorption and uncertainty about the marginal price at which duration supply clears. A low bid-to-cover ratio relative to the prior auction history for the same maturity may indicate weaker demand or reduced absorption capacity. The preregistered directional prediction is that a higher weak-demand score is associated with higher subsequent yield variance.

This is a forecasting hypothesis, not a directional return or trading-PnL hypothesis. A positive result would establish incremental volatility-forecast information only; it would not establish a profitable strategy.

## Candidate universe and exclusions

Use all nominal coupon Treasury note and bond auctions in the historical source that can be matched to a daily constant-maturity yield series and satisfy the frozen data-quality rules. The initial candidate maturity buckets are the standard benchmark maturities represented by the available daily constant-maturity series. Include every candidate bucket that passes the same minimum-history and event-alignment criteria; do not hand-pick buckets after seeing model results.

Exclude bills because their discount-yield conventions and very short maturities are not comparable to the selected coupon-yield curve points. Exclude inflation-protected securities and floating-rate notes because their yield mechanics differ from nominal fixed-rate coupon securities. Exclude any maturity for which the source cannot reliably identify the security type or inflation-protection status, or for which the matched daily yield history is inadequate. Report all excluded rows and maturity buckets in the source manifest.

## Frozen data sources

1. U.S. Treasury Fiscal Data historical Treasury Securities Auctions Data, legacy endpoint: https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query
   - Required semantic fields: auction date (or competitive auction close date), security type, security term, bid-to-cover ratio, CUSIP, and a description or inflation-protection flag sufficient to exclude non-nominal securities.
   - The newer auction table is not used for long history because its historical backfill is incomplete; the legacy endpoint is retained during the transition period.
2. Federal Reserve Bank of St. Louis FRED daily constant-maturity Treasury yield series: https://fred.stlouisfed.org/series/DGS2, https://fred.stlouisfed.org/series/DGS3, https://fred.stlouisfed.org/series/DGS5, https://fred.stlouisfed.org/series/DGS7, https://fred.stlouisfed.org/series/DGS10, https://fred.stlouisfed.org/series/DGS20, https://fred.stlouisfed.org/series/DGS30
   - Retrieve the public CSV download for each eligible maturity. No API key, credential, or paid data is permitted.

The intended backtest sample begins 2000-01-01 and ends 2026-11-27. The source preflight must first verify the actual endpoint schema, pagination, date coverage, positive bid-to-cover values, maturity mapping, missingness, freshness, and same-day plus five-future-observation alignment. A successful HTTP response alone is not source acceptance.

## Source acceptance gates

Accept the source only if all of the following hold:

- The historical auction endpoint exposes the required auction-date, security-type, maturity, bid-to-cover, CUSIP, and non-nominal-security identification fields.
- At least four maturity buckets each have at least 25 matched auction events and at least 1,000 valid daily yield observations.
- At least 250 total auction events have an exact auction-date match and five subsequent valid daily yield observations.
- At least 95% of eligible nominal note/bond rows have a positive, parseable bid-to-cover ratio.
- The auction dataset's latest usable event is no more than 45 calendar days old and the common latest eligible yield date is no more than seven calendar days old at retrieval.
- Pagination is complete, duplicate event keys are reconciled, raw-response hashes are recorded, and no missing observations are filled with zero or silently forward-filled.

If a required field or gate fails, do not implement the model. Diagnose the exact source limitation, try only a materially different authorized route if justified, and close INCONCLUSIVE/INFEASIBLE if the source remains unsuitable.

## Frozen model specification (implementation only after source acceptance)

- Event time: competitive auction close date. Use the first five available daily yield changes strictly after the auction-date close; do not include an auction-day-to-prior-day change in the target.
- Target: log of the mean squared change, in basis points, of the matching daily constant-maturity yield over the next five available business-day observations.
- Demand feature: weak-demand score equal to the negative z-score of the auction's bid-to-cover ratio relative to the preceding 52 auctions in the same maturity bucket. Use at least 12 prior auctions; calculate mean and standard deviation using prior observations only. Higher values mean weaker demand.
- Baseline predictors: log trailing 20-observation realized yield variance, log trailing 5-observation realized yield variance, and maturity fixed effects. All predictors use data available no later than the auction close.
- Augmented model: identical baseline plus the weak-demand score. Fit ordinary least squares; no parameter search, feature search, or post-hoc maturity selection.
- Chronology: split unique auction dates into 60% train, 20% validation, 20% test. Purge any training or validation event whose five-day target window reaches the next split. No random split. Do not use test results to revise the specification.
- Primary metric: RMSE of log future five-day realized variance. Secondary metrics: out-of-sample R-squared and the mean paired squared-error difference (baseline loss minus augmented loss).
- Inference: 2,000 paired bootstrap replications clustered by auction date on the untouched test period. Keep all maturity rows for a sampled date together.

## Frozen decision criteria

- Minimum test evidence: at least 100 test event rows, 50 distinct test auction dates, and four eligible maturity buckets. If not met, disposition is INCONCLUSIVE.
- Support the hypothesis only if the augmented model reduces RMSE by at least 1.0% on both validation and test, the 95% date-cluster bootstrap confidence interval for baseline-minus-augmented test squared error is strictly above zero, and the weak-demand coefficient is positive.
- If the sample minimum is met but any support criterion fails, reject this specification as REJECTED. No cosmetic retuning under this hypothesis ID.
- If the source or implementation gates remain unresolved at expiry, use INCONCLUSIVE/INFEASIBLE, not a performance rejection.

## Final source-feasibility disposition — 2026-11-28

**Disposition: INCONCLUSIVE/INFEASIBLE for this frozen source design.** This is not a performance NO-GO and does not falsify the economic mechanism.

- Post-repair source-preflight run [46155952373](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46155952373) completed successfully against exact source commit `112465d558f0f7202ff1241cba743022b6315048`. All 14 deterministic preflight tests passed.
- The legacy Treasury auction endpoint returned 7,905 rows over eight complete pages, 1,635 unique nominal note/bond events, a 99.9389% positive bid-to-cover fraction, zero conflicting duplicate keys and zero unclassified nominal-security rows. Its latest accepted auction date was 2026-10-08, 51 calendar days before retrieval, so the frozen 45-day freshness gate failed.
- All seven FRED series (DGS2, DGS3, DGS5, DGS7, DGS10, DGS20 and DGS30) timed out at the 60-second request bound. An independent GitHub-hosted runner probe of the exact DGS2 CSV URL over HTTP/1.1 also timed out after 60,002 ms with zero bytes received. Do not repeat this unchanged route.
- The runner probe [46153712371](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46153712371) did establish that Treasury's daily par-yield XML endpoint returned HTTP 200 with 227 observations for 2026, and the updated Treasury Securities Auctions v2 API returned HTTP 200 with a 20-record recent sample through 2026-11-25. Those are connectivity/sample diagnostics only; full historical yield coverage, full updated-auction pagination and overlap reconciliation were not established.
- The complete source manifest is preserved in [preflight-summary.json](../reports/generated/treasury-auction-demand-yield-vol/46155952373/preflight-summary.json); the original full workflow artifact is available from the run for 30 days.
- No forecasting model was implemented and no empirical backtest or performance result was produced.

Any attempt to continue the same economic question using Treasury's XML yield curve and updated auctions API changes the frozen source design. Admit it under a new hypothesis/experiment ID and a fresh difficulty-adjusted timebox; do not silently amend or reset this preregistration.

## Current stage

CLOSED — INCONCLUSIVE/INFEASIBLE (source design). No model implementation, empirical backtest or performance conclusion.
