# DOL state-IUR first-release archive preflight

- **Task ID:** DOL-STATE-IUR-ARCHIVE-PREFLIGHT
- **Status:** ACTIVE — source feasibility only
- **Candidate hypothesis:** QFR-2026-12-01-DOL-STATE-IUR-DISPERSION-EQUITY-BOND-CORR-01
- **Difficulty:** LOW
- **Start:** 2026-12-01T13:25:06Z
- **Maximum substantive cycles:** 2
- **Implementation deadline:** 2026-12-02T13:25:06Z
- **Final source-feasibility conclusion deadline:** 2026-12-03T13:25:06Z
- **Expiry rule:** If full source acceptance and a defensible target cannot be established by the conclusion deadline, close this exact route as INCONCLUSIVE/INFEASIBLE. Do not infer a performance NO-GO, extend the clock or admit a model.

## Purpose

Determine whether archived U.S. Department of Labor (DOL) Weekly Claims News Release PDFs provide a sufficiently complete, reproducible, point-in-time history of state-level insured unemployment rates (IUR) for a new spatial labor-stress research candidate.

This is a source task only. It does not admit a hypothesis, authorize model fitting, authorize a backtest or count toward the daily empirical-backtest KPI.

## Critical source distinction

Use the **ETA-539 state-of-residence table** in the archived weekly release PDF. It contains state-level insured-unemployment rates under the STATE (%) field.

Do **not** substitute the separate ETA-538 advance state-claims table. ETA-538 reports claims by the state liable for payment before interstate sorting; the DOL technical notes distinguish this from the following-week ETA-539 report, which reflects claimants by state of residence.

For the ETA-539 panel, use only the current first-published state values in the archived PDF for that release. Do not use the prior-week or change columns as first-release observations: the release notes state that those change columns reflect revisions to prior-week state submissions.

## Initial sample anchors

The four cross-era PDFs remain fixed regression anchors within the full-history audit:

| Release date | PDF | Initial-claims week | State-IUR week |
|---|---|---|---|
| 2015-07-02 | https://oui.doleta.gov/press/2015/070215.pdf | 2015-06-20 | 2015-06-13 |
| 2020-01-02 | https://oui.doleta.gov/press/2020/010220.pdf | 2019-12-21 | 2019-12-14 |
| 2025-01-02 | https://oui.doleta.gov/press/2025/010225.pdf | 2024-12-21 | 2024-12-14 |
| 2026-11-25 | https://oui.doleta.gov/press/2026/112526.pdf | 2026-11-14 | 2026-11-07 |

The release page states that weekly claims releases are normally published Thursday at 8:30 a.m. Eastern, with holiday exceptions. The 2026-11-25 sample is an explicit Wednesday holiday-shifted release. Each PDF's first page must independently confirm its actual date and 8:30 a.m. Eastern timestamp.

The state-IUR observation is **18–19 calendar days old at publication** in these four anchors; the initial-claims week in the same table is 11–12 days old. DOL technical notes describe continued claims as a lagging rather than leading labor-market indicator. This materially weakens the candidate's short-horizon economic rationale. Do not ignore or conceal the lag: assess whether a slow-moving cross-state stress-dispersion measure can plausibly add information about future equity–Treasury correlation, and close the candidate if it cannot.

## Archive-inventory reconciliation discovered on 2026-12-01

The first full archive-index screen found 588 in-scope release dates and 588/588 PDF URLs returning a PDF response. It initially showed eight weekly gaps. One is an archive-index omission, not a missing release: the official DOL newsroom retains the **2019-10-17** weekly release at [20191832.pdf](https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf). Its first page states 8:30 a.m. Eastern on Thursday, October 17, 2019; its ETA-539 table is present and includes the current STATE (%) values for the 53 jurisdictions. The full-history audit must add this as an official DOL newsroom fallback, verify it from the PDF itself and retain its SHA-256. See the [DOL newsroom release page](https://www.dol.gov/newsroom/releases/eta/eta20191017).

The remaining seven weekly gaps are the Thursdays **2025-10-02 through 2025-11-13**. DOL told Bloomberg that weekly reports were not released during the federal shutdown and that the missed reports would not be published; Reuters separately reported DOL's clarification that weekly claims data would not be released during a shutdown. Treat these as documented non-publication weeks, not seven missing PDF files, while preserving the missing observation weeks in the panel. Sources: [Bloomberg, 2025-11-18](https://news.bloomberglaw.com/daily-labor-report/us-weekly-jobless-claims-data-to-be-released-thursday-dol-says) and [Reuters, 2025-09-30](https://www.reuters.com/world/us/us-weekly-jobless-claims-report-will-not-be-released-if-government-shuts-down-2025-09-30/).

After this reconciliation, the expected source inventory is **589 official releases** (588 archive-index releases plus the 2019-10-17 newsroom fallback), with seven documented non-publication weeks. This is a candidate inventory, not yet an accepted full state panel: all 589 PDFs still require full retrieval, first-page date/time verification, ETA-539 parsing, 53-jurisdiction value extraction, estimated-row/missingness/schema accounting and hash preservation.

## Required acceptance gates

1. Reconstruct the complete official release-date inventory from the first state-IUR PDF sample (2015-07-02) through the latest available release.
2. Verify each expected archived PDF, actual release date/time, holiday exception and missing-document count. Do not assume every Thursday URL exists.
3. Verify that the ETA-539 state-IUR table is identifiable across all material PDF/schema eras, including the state-of-residence semantics and the observation week.
4. Quantify state/jurisdiction coverage, missing values, estimated rows, duplicates, schema changes and any structural breaks. Do not silently fill missing states or rates.
5. Reconstruct only first-published current-week state-IUR values from each release PDF; preserve PDF hashes and release metadata. Keep later revisions separate.
6. Establish a defensible historical release calendar and strictly post-release target interval.
7. Independently validate a daily equity and Treasury market target, including coverage, revisions, close timestamps, holidays and at least 200 non-overlapping eligible weekly forecasts. The candidate target is next-five-session realized equity–Treasury correlation; it is not accepted yet.
8. Quantify the state-IUR observation age at publication and explicitly assess the lagging-indicator limitation; do not assume a 5-session forecast is economically justified.
9. Complete a novelty review against the existing JOLTS labor-dispersion idea and prior market-correlation experiments before any hypothesis admission.

## Preliminary market-target screen — 2026-12-01 (NOT ACCEPTED)

The independent target screen has identified a material measurement constraint:

- FRED's **SP500** daily series covers 2016-12-01 through 2026-11-27 in the retrieved table data. It is a price index (dividends excluded), observed at the S&P 500 market close, normally 4:00 p.m. ET. FRED's series notes limit daily history to ten years and mark the series as copyrighted with pre-approval required. Source: https://fred.stlouisfed.org/series/SP500 and https://fred.stlouisfed.org/data/SP500.
- The official Treasury 10-year constant-maturity yield (DGS10) is a daily yield series, not a Treasury total-return index. Treasury's methodology says its indicative bid-side inputs are obtained at or near 3:30 p.m. ET; rates are ordinarily posted by 6:00 p.m. ET. The Treasury curve methodology changed on 2021-12-06 from the prior quasi-cubic Hermite spline method to the monotone-convex method. Sources: https://fred.stlouisfed.org/series/DGS10 and https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology.
- FRED's Nasdaq Compoundr U.S. Treasury 10-Year Note Total Return Index begins only on 2025-07-16 in the retrieved series catalogue and therefore supplies far fewer than the required 200 non-overlapping weekly forecast origins. Source: https://fred.stlouisfed.org/tags/series?t=10-year%3Bdaily%3Bu.s.+treasury.

**Current target decision: NOT ACCEPTED.** The readily available long-history pair is S&P 500 price returns versus Treasury-yield changes, not two synchronized total-return series. The 3:30 p.m. Treasury input time and 4:00 p.m. equity close also differ by 30 minutes. Calling negative DGS10 changes a Treasury *return* would overstate what the data measure. A clearly labelled yield-shock / bond-price proxy could be considered only as a separately specified target with its own acceptance tests, explicit 30-minute alignment limitation, DGS10 vintage/revision treatment and methodology-break handling. Do not silently substitute that proxy into this candidate's frozen next-five-session realized equity–Treasury return-correlation target.

The ten-year SP500 price history appears long enough for the numerical 200-week minimum, but its dividend exclusion, copyright restriction and revision/vintage treatment still require explicit handling. No target data were downloaded or backtested in this screen; no hypothesis or model is admitted.

## Stop conditions

- The four cross-era anchors are regression checks only; source acceptance requires the full-history panel and every remaining target gate.
- A parser/network error is execution_status=ERROR, not source non-acceptance.
- A completed full-history audit may still have source_acceptance=NOT_ACCEPTED; that is a valid source-feasibility result, not a model or backtest.
- If a full archive or target gate fails, document the exact missing dimension and close this source route by the hard deadline.
- No model, backtest, hypothesis timebox or strategy ranking is authorized by this task.

## Execution

- Exact control-PR command: /qfr-preflight-dol-state-iur-source
- Workflow: .github/workflows/dol-state-iur-source-preflight.yml
- Archive discovery / bounded index screen: research/dol_state_iur_source_preflight.py
- Full-history parser: research/dol_state_iur_full_history.py
- Deterministic tests: research/test_dol_state_iur_source_preflight.py and research/test_dol_state_iur_full_history.py
- Persisted manifest: reports/generated/dol-state-iur-full-history/<run_id>/full-history.json

The workflow performs a bounded full-history audit of all 588 archive-index PDFs plus the verified 2019-10-17 DOL newsroom fallback (589 candidates). It downloads and parses PDFs in memory with three concurrent workers, preserves every PDF SHA-256 and release metadata, and commits the extracted 53-jurisdiction first-release panel plus a metadata-only manifest. Raw PDFs are not persisted. Seven documented 2025 shutdown non-publication weeks remain explicit gaps.
