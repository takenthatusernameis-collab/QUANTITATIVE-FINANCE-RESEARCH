# Session report — NY Fed Primary Dealer API source screen and repository audit

- **Session ID:** session-nyfed-primary-dealer-source-screen
- **Timestamp:** 2026-11-30T21:26:00Z
- **Main commit at first report commit:** `9a47d3cbef0b25ec324155f4cfb8686b4d013867`
- **Final source-probe code commit:** `3fe2ff2a95505ed803b5aabf51c43f149d59a1d2`
- **Objective:** inspect the current repository state, complete the daily research handoff, and test whether the public New York Fed Primary Dealer Statistics API offers a viable new research-data route without admitting an unsupported hypothesis.

## RESEARCH OUTPUT

### Daily KPI — achieved before this source screen

The 2026-11-30 UTC minimum was already met by the admitted OFR collateral-rate-wedge / SOFR tail-dispersion experiment:

- Backtest: [run 46330294220](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330294220) — successful real-data execution and evidence persistence.
- Disposition: **SUPPORTED FORECASTING EVIDENCE — PROVISIONAL**.
- Validation RMSE improvement: **3.9411%** across 410 forecasts.
- Test RMSE improvement: **2.4895%** across 416 forecasts.
- Test paired squared-error improvement 95% moving-block bootstrap interval: **[+0.00005666, +0.00010993]** percentage-points squared; 2,000 replications, block length 20, seed 20261130.
- Persisted predictions were independently recomputed and matched the result manifest to below (10^{-12}).

This is forecasting evidence for the frozen specification, not causality, strategy PnL, an independently validated edge or permission for live use. The source is a current preliminary-series snapshot, not a complete historical archive of first-publication vintages; historical preliminary revisions cannot be ruled out. The provisional qualification remains mandatory.

### New source screen — New York Fed Primary Dealer Statistics

**Outcome: STRUCTURE VERIFIED / SOURCE NOT ACCEPTED / NO HYPOTHESIS ADMITTED / NO BACKTEST RUN.**

The GitHub-hosted runner successfully reached all four tested official API endpoints. The initial structure screen was [runner probe #21](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46516518364); the final per-series integrity and coverage screen was [runner probe #22](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517938031), dispatched through authenticated control-PR bridge [#79](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517923753).

| Official API response | HTTP | Structural result |
|---|---:|---|
| `/api/pd/list/seriesbreaks.json` | 200 | 6 structural series-break records |
| `/api/pd/list/timeseries.json` | 200 | 1,539 catalog records |
| `/api/pd/list/asof.json` | 200 | 1,980 as-of-date records |
| `/api/pd/latest/SBN2024.json` | 200 | 1,539 current-series values; 1,539 unique keyids; no missing values/as-of dates |

The six structural periods begin on 1998-01-28, 2001-07-01, 2013-04-01, 2015-01-01, 2022-01-05 and 2024-07-03. These are schema-era boundaries, not evidence that series definitions and units are continuous across them. The 1,539-row time-series catalog returned only the current `SBN2024` break; it is not a complete cross-era catalog.

The latest `SBN2024` response is a per-series latest-value view, not a synchronized weekly snapshot. Its 1,539 values had five as-of dates: 1,099 on 2026-11-18; 88 on 2026-11-17; 88 on 2026-11-12; 220 on 2026-10-30; and 44 on 2026-10-20. Thus 440/1,539 (28.6%) of series were older than the maximum date, with the oldest value 41 days old at the audit. All 1,539 keyids were unique; there were zero duplicate keyids, missing as-of dates or missing values. The normal publication schedule is Thursday at approximately 4:15 p.m. for the previous week's statistics, but the current New York Fed page displayed a technical-update warning.

Downloaded-response SHA-256 values:

- Series-break catalog: `ef2ba93b10af9551181daf5a6f013dab9774ad0c84b9136d51fc17b79164ab78`
- Time-series catalog: `77a7805ffdf634d259bdc94c8eb4ff9f44acb7c5ea7c1246f05152a971d4c7c0`
- As-of-date index: `393dd516c49e06246505ec77c5b402687bd240780b42eb118a3b9d43e862e2f2`
- Latest `SBN2024` response: `ec0ec2ea3757cfe7fe0fab419ffb2dd97267f4feb960e5891c7c7477e626b062`

**Acceptance blockers:**

1. The tested API exposes current values and observation/as-of dates, but no historical first-publication-vintage archive was identified. An observation date is not a release-vintage timestamp.
2. The New York Fed explicitly says data may reflect revisions since prior publication. It also suppresses a category when fewer than three dealers report, warns that totals may not add due to rounding, and states that it does not audit dealer submissions.
3. Six schema eras require explicit series-ID, definition and unit mapping before historical concatenation. The current catalog count alone does not establish semantic continuity or usable coverage for any selected feature.
4. The current latest response is stale relative to the normal weekly publication schedule.
5. The dealer-constraint mechanism is already studied. A 22 April 2026 *Review of Financial Studies* article by Bräuning and Stein uses confidential microdata and finds that tighter primary-dealer constraints reduce Treasury positions and aggregate turnover, increase intermediation margins, amplify yield responses to net-demand shifts and weaken auction outcomes. A public-aggregate study would therefore need to demonstrate a distinct incremental forecasting contribution; it must not claim to discover the underlying mechanism.

The as-of index contained 1,980 records with no duplicate dates within any series break: SBP2001 179 (1998-01-28–2001-06-27); SBP2013 613 (2001-07-04–2013-03-27); SBN2013 92 (2013-04-03–2014-12-31); SBN2015 635 (2015-01-07–2021-12-31); SBN2022 234 (2022-01-05–2024-06-28); SBN2024 227 (2024-07-03–2026-11-18). These are observation/as-of dates, not release-vintage dates.

The OFR Short-Term Funding Monitor also republishes a subset of New York Fed Primary Dealer Statistics, typically adding the weekly release on the following business day. That is a useful access cross-check, not an independent source or a solution to the vintage problem.

No series was selected, no recurring capture was created, and no candidate was added to the hypothesis registry. Reconsider only after a bounded review identifies a usable point-in-time archive or a defensible prospective design with a current admitted research objective. Do not backtest current-vintage historical values as if they were first-release observations.

## INFRASTRUCTURE AND EXECUTION

### Runner probe improvement

Updated `.github/workflows/runner-network-probe.yml` to:

- Probe the four official New York Fed Primary Dealer API endpoints.
- Parse nested JSON structure, collection counts, date fields and response hashes rather than treating HTTP 200 as source acceptance.
- Use HTTP/1.1 in the generic endpoint loop after the FRED landing-page request produced an HTTP/2 stream error.
- Replace the World Bank root URL, which returned 404, with a valid one-observation GDP indicator request.

The first probe implementation exposed a shell-array interpolation defect. It was corrected, then the nested `pd` structure and date-field parser were improved and rerun. Final run #21 passed and reported the expected 6 / 1,539 / 1,980 / 1,539 structures. The generic FRED landing-page request still returned HTTP 000 after its bounded timeout; this does not prove that FRED data endpoints are unavailable. The valid World Bank sample endpoint returned HTTP 200. SEC probes correctly remained `BLOCKED_NO_CONTACT_EMAIL`; no placeholder identity was sent.

### CI and repository state

- Final admission guard: [run #138](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517876355) — `RESEARCH_ADMISSION_GUARD=PASS`, 208 tests run, 4 existing optional-dependency skips, zero failures.
- Final control-PR bridge: [run #79](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517923753) — success.
- Final NY Fed source probe: [run #22](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517938031) — success.
- Complete Actions inventory: **1,595 total runs; 1,595 returned across 16 pages; 1,595 unique run IDs**.
- Runs created on 2026-11-30: **135**. Most were admission-guard, bridge and source-preflight activity; only one was an empirical hypothesis backtest. The 69 admission-guard and 33 bridge executions are operational activity, not 102 research experiments. Run count is not research throughput.
- Active, queued, waiting or requested runs at final inspection: **0**.
- Open pull requests: only PR #15, intentionally open and draft as the authenticated control surface.
- Open standalone issues: **0**.

## CHANGED

- `.github/workflows/runner-network-probe.yml`: bounded New York Fed Primary Dealer API structure probe, valid World Bank sample route and HTTP/1.1 transport handling.
- This session report: durable source-screen evidence and handoff.
- `README.md`: source-screen disposition and latest-session pointer.
- No hypothesis registry, research model, target, holdout or backtest specification was changed.

## VERIFIED / UNVERIFIED

**VERIFIED**
- All four tested New York Fed API endpoints returned HTTP 200 and valid JSON.
- The six series-break records, 1,539 catalog rows, 1,980 as-of-date records and 1,539 latest values were parsed.
- Latest SBN2024 observation date was 2026-11-18.
- The final runner probe, control bridge and admission guard completed successfully.
- The complete Actions run inventory was enumerated.

**UNVERIFIED / BLOCKED**
- Historical first-publication values and revision-vintage completeness.
- Semantic comparability of selected series across all six structural eras.
- Whether any dealer-position/fails/financing feature adds incremental predictive information beyond established baselines and existing dealer-constraint research.
- Whether the current New York Fed publication delay is temporary.
- SEC source access remains blocked until an authorized project contact is configured; no contact was invented.



## Follow-up verification and correction — 2026-11-30T21:34:04Z

The first source-summary pass displayed only the first 20 date fields and did **not** establish that every latest-series value shared one as-of date. That earlier interpretation was too strong. The expanded [run #22](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46517938031) computed the complete per-series date distribution and supersedes any reading of the initial summary as a synchronized snapshot.

The corrected results are recorded above: 1,099 values dated 2026-11-18 and 440 older values, ranging back to 2026-10-20; all 1,539 keys are unique and have non-missing values/as-of dates. The as-of index has 1,980 records, with no duplicate dates within the six series breaks. The latest probe, bridge and guard are #22, #79 and #138 respectively. The full Actions inventory was re-enumerated after those runs: 1,595/1,595 records across 16 pages, 135 created today, and zero active/queued/waiting/requested runs.

This correction preserves the original response hashes; it changes only the interpretation of per-series freshness. The source remains `NOT_ACCEPTED`.

## NEXT

1. Keep the NY Fed Primary Dealer source at `NOT_ACCEPTED`; do not admit or backtest it on current-vintage history.
2. Do not start a recurring capture without a distinct admitted hypothesis, named consumer, expiry and stop condition.
3. Prioritize a materially different source and predictive mechanism with explicit publication timestamps or a documented vintage archive.
4. Preserve the provisional OFR result and do not retune or reuse its test sample.
5. Keep source preflight, CI and bridge activity subordinate to producing independently reproducible empirical knowledge.

No paid data was acquired, no credentials were created, no live trading or capital deployment occurred, and no strategy was promoted.
