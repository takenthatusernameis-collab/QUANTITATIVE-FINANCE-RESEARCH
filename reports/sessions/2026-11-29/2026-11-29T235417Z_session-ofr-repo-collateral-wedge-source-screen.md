# Session report — OFR collateral-rate wedge research screen and source preflight

- **Session ID:** session-ofr-repo-collateral-wedge-source-screen
- **Timestamp:** 2026-11-29T23:54:17Z
- **Starting main commit:** 59986d351737ccb66412146a2e372acba16e4ca0
- **Objective:** Reconcile the current factory state, identify a materially distinct source-feasible quantitative question, and add a bounded source preflight before admitting any model or backtest.

## RESEARCH SCREEN

The current registry has no active admitted hypothesis. The latest completed real-data backtest is the BGCR repo-rate dispersion forecast, closed REJECTED under its frozen criteria. Cboe market-volume, CFTC FCM and Treasury/TGA candidates remain unadmitted or parked because source-acceptance gates are unresolved. No old hypothesis was reopened.

Candidate question:

> Does the lagged tri-party agency/GSE-minus-Treasury collateral-rate wedge predict the next-five-business-day SOFR 99th-minus-1st percentile dispersion beyond the recent SOFR dispersion baseline?

Mechanism: differences in collateral-class funding costs may reveal repo-market segmentation or funding pressure before that pressure appears in the tail dispersion of Treasury-collateral repo transaction rates. This is a predictive association, not a causal claim.

### Novelty boundary

The literature screen found adjacent, but not identical, work:

- Schulhofer-Wohl, **A Simple Measure of Monetary Policy Transmission** (Dallas Fed, 16 December 2025), uses within- and across-money-market rate dispersion and New York Fed transaction-rate percentiles to measure contemporaneous monetary-policy transmission. It does not test the proposed lagged collateral-class wedge as a predictor of future SOFR tail dispersion: https://www.dallasfed.org/research/economics/2025/1216-sws-transmit
- David-Pur, Galil, Rosenboim and Shapir, **Shedding Light on the Dynamics of the Secured Overnight Financing Rate** (first published 12 December 2023; journal issue 2024), examines SOFR-EFFR and SOFR-IOER spreads, end-of-month effects and Fed repo interventions, not the proposed cross-collateral predictive test: https://doi.org/10.1111/irfi.12439
- Kahn, Karunamuni and Paddrik, **Short-Circuiting Short-Term Funding** (OFR Working Paper 26-02, 10 February 2026), simulates operational outages and their effects on tri-party repo rates and volumes using transaction-level data; it does not run the proposed public-series forecasting test: https://www.financialresearch.gov/working-papers/files/OFRwp26-02_short-circuiting-short-term-funding.pdf

This is a focused novelty screen, not a claim that the entire literature has been exhausted. The feature family is not new in isolation; the distinct question is its lagged, out-of-sample predictive content for future SOFR distributional dispersion.

## SOURCE SEMANTICS IDENTIFIED

**OFR U.S. Repo Markets Data Release**
- Official source: https://www.financialresearch.gov/short-term-funding-monitor/datasets/repo/
- Documentation: https://www.financialresearch.gov/short-term-funding-monitor/documentation/
- Candidate preliminary series: REPO-TRIV1_AR_AG-P (agency/GSE collateral) and REPO-TRIV1_AR_T-P (Treasury collateral), both tri-party average rates excluding Federal Reserve transactions.
- OFR states that preliminary data are published daily at approximately 15:00; tri-party observations are generally available with a two-business-day lag. Missing values may result from no trading or disclosure edits. Final series are released quarterly and are not revised after final publication.
- Only preliminary series are proposed for the experiment; final quarterly series must not be substituted. Missing values must not be filled.

**New York Fed SOFR**
- Official source: https://www.newyorkfed.org/markets/reference-rates/sofr
- Publication and revision information: https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates
- SOFR is published approximately 08:00 ET on the business day following its value date. Same-day corrections may be published around 14:30 ET. The feature is therefore treated as available at 15:00 ET on the second business day after the OFR tri-party observation; the target begins with the next SOFR effective-date observation, not the already-published same-day value.

## IMPLEMENTATION IN THIS SESSION

- The first dispatch reached the fixed target workflow but failed before checkout or any data request: the generated YAML contained literal backslashes before GitHub expression delimiters, so provenance inputs did not match. This was an execution-wiring defect, not a source failure. The workflow expressions were corrected, and a regression assertion was added before retrying.
- Add a read-only, bounded runner preflight for the two exact OFR preliminary series and the official NY Fed SOFR percentile history.
- Validate API metadata, preliminary vintage, date coverage, freshness, missingness, disclosure-edit rows, percentile integrity, hashes and the exact two-business-day/forward-only alignment.
- Persist only a metadata/coverage manifest; do not persist raw source data.
- Add a fixed PR #15 command and task-specific workflow with exact source-SHA provenance, bounded execution, read-only retrieval permissions and a separate fast-forward-checked evidence-persistence job.
- No hypothesis is admitted, no timebox is started, no model is implemented and no backtest is run in this source-preflight stage.

## DAILY KPI

- **2026-11-29 UTC:** met by the distinct BGCR real-data backtest run 46208319167.
- **2026-11-30 UTC:** not yet due at session start (current UTC time 23:54:17 on 29 November); must be met by a distinct completed real-data hypothesis backtest after 00:00 UTC. A source-preflight run alone does not count.

## UNVERIFIED / BLOCKED

- The first regression-guard run after the NA handling change caught an obsolete test that still expected a missing percentile field to raise. The intended behavior is to retain the date and mark its percentile target missing. The test now checks genuinely malformed numeric data, and paired repo coverage uses the union of source dates as its denominator so dates omitted by either series cannot inflate coverage.
- The next live run reached both official APIs and found 2,161 SOFR observations, but two historical rows (2019-05-31 and 2021-08-05) carry literal NA values for both percentile fields. The source itself is not unavailable. The parser now preserves those effective dates in the business-day calendar, marks their percentile target as missing, excludes only forecast windows that include a missing target, and applies a 1% maximum percentile-missingness gate. No imputation is permitted.
- The first corrected dispatch passed provenance, checkout and all deterministic tests, then the live NY Fed SOFR response was rejected by the parser (2,161 rows classified invalid). This is a schema/field interpretation issue until diagnostics identify the exact fields; it is not evidence that the source is unavailable. The parser now records a small bounded sample of field names/values on schema failure and no longer requires volume, which is not part of the hypothesis feature or target. A fresh run is required before any source-acceptance decision.
- Exact API history, source freshness, missingness and aligned sample count remain unverified until the GitHub-hosted runner executes the new preflight.
- The historical preliminary-series behavior must be retained as a distinct vintage; final quarterly values are not interchangeable with preliminary observations.
- The candidate remains NOT ADMITTED until the source preflight is accepted and a frozen LOW/MEDIUM/HIGH timebox is recorded.

## NEXT

1. Dispatch the bounded source preflight through the exact owner-authenticated PR #15 command and verify bridge and target runs.
2. If source acceptance passes, preregister the fixed forecast specification with a difficulty-adjusted timebox, deterministic tests and a push-triggered [QFR-ADMIT] research: workflow in one complete commit.
3. If source acceptance fails, preserve the manifest, close the candidate as INCONCLUSIVE/INFEASIBLE or keep it parked with a specific unresolved gate; do not fit a model to unaccepted data.
4. Keep PR #15 open and draft. No paid data, secrets, live trading or capital deployment.
