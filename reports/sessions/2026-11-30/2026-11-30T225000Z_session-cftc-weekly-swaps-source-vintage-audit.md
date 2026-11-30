# Session report — CFTC Weekly Swaps source-vintage and methodology audit

- **Session ID:** session-cftc-weekly-swaps-source-vintage-audit
- **Timestamp:** 2026-11-30T22:50:00Z
- **Main commit at start:** `1ee12e7cb17953509606ef3c6e8712a4abd78d9d`
- **Final evidence commit before this report:** `1ee12e7cb17953509606ef3c6e8712a4abd78d9d`
- **Objective:** complete the pending CFTC Weekly Swaps source screen, verify historical release/reporting-period semantics, sample both proposed/current-era archive material, and persist the strongest defensible disposition without admitting an unsupported hypothesis.

## RESEARCH OUTPUT

**Outcome: EXECUTION COMPLETED / SOURCE NOT ACCEPTED / NO HYPOTHESIS ADMITTED / NO BACKTEST RUN.**

The final bounded preflight is [Actions run #46530754862](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46530754862), dispatched through the authenticated control-PR bridge. Both the `preflight` and `persist-evidence` jobs completed successfully. The final manifest is [preflight.json](../../generated/cftc-weekly-swaps-source-preflight/46530754862/preflight.json).

### Archive inventory

| Measure | Verified result |
|---|---:|
| Matched XLSX workbook links | 678 |
| Earliest matched workbook date | 2012-12-05 |
| Latest matched workbook date | 2026-11-30 |
| Latest matched workbook age at retrieval | 0 days |
| Largest gap between matched dates | 98 days |
| Largest gap interval | 2014-03-12 to 2014-06-18 |
| Duplicate publication-date conflicts | 0 |
| Invalid filename dates | 0 |
| Archive/documentation HTTP checks | All passed |

**Important scope qualification:** 678 is the number of XLSX links matching the current filename parser, not a verified count of every CFTC archive publication. The official archive page also lists proposed-version publication dates in November 2012 before the earliest XLSX date matched by this parser. Those dates are not represented in this 678-file XLSX inventory. The archive page states that it contains both proposed and current report versions; its proposed version began in 2012 using voluntary submissions and external sources rather than SDR data. SDR reporting began on 2013-01-01 and was incorporated into current reports in phases. Do not describe the complete archive as one homogeneous SDR-derived series.

### Representative workbook and vintage checks

The final screen parsed 13 representative workbooks spanning the earliest matched file, the proposed/current-era boundary, historical Wednesday releases, the observed move to Monday releases, documented methodology changes and the latest report.

- **12/13** sampled workbooks had a workbook Release Date matching the archive filename date.
- **12/13** sampled workbooks had a Reporting Period As Of value matching the schedule-aware expected date.
- All 13 had a Table of Contents and numbered table titles.
- All 13 contained at least seven of the eight expected core terms.
- The earliest matched workbook, 2012-12-05, lacked both the Release Date and Reporting Period As Of fields. Its archive label is not a substitute for an independently verified workbook vintage. The 2013-12-18 sample did contain both fields and matched the reporting-period rule.

The 12 matching samples were:
2013-12-18, 2014-12-03, 2016-01-06, 2018-07-05, 2018-10-17, 2020-01-08, 2020-12-02, 2020-12-14, 2022-01-03, 2023-01-02, 2024-01-01 and 2026-11-30.

The first sample's missing metadata deliberately leaves the all-samples acceptance checks false. This is a valid completed non-acceptance result, not a workflow execution error.

### Historical publication schedule correction

The initial parser incorrectly applied the current Monday schedule to historical Wednesday reports. The workbook-level evidence exposed this: five historical samples did not match the Monday-derived reporting period.

I checked the official CFTC sources and corrected the rule:

- The 2013 CFTC announcement says the report was published Wednesday at 3:30 p.m. Eastern and that a Friday reporting week appeared on the second following Wednesday, 12 days later.
- The current CFTC release schedule says Monday at 3:30 p.m. Eastern and defines the reporting period as the Friday two and a half weeks before the Monday publication date, 17 days earlier.
- The archive's visible dates show a last observed Wednesday release on 2020-12-02 and a first subsequent Monday release on 2020-12-14. This is an archive-observed transition, not an independently located formal policy-change notice.
- One-day holiday delays are handled by mapping a Thursday publication to the preceding nominal Wednesday, or a Tuesday publication to the preceding nominal Monday. Other weekdays are deliberately unclassified.

The final 13-sample run passed both reporting-period and release-date checks for 12 samples; the 2012 sample remains unverified because its workbook lacks those fields.

Official references:
- [CFTC current release schedule](https://www.cftc.gov/MarketReports/SwapsReports/ReleaseSchedule/index.htm)
- [CFTC archive and historical methodology notes](https://www.cftc.gov/MarketReports/SwapsReports/Archive/index.htm)
- [CFTC 2013 weekly-report announcement](https://www.cftc.gov/PressRoom/PressReleases/6780-13)

### Methodology and source semantics

The CFTC archive itself documents material breaks:
- 2015-10-28: notional estimates for Equity, FX and Commodities were removed and cross-currency swaps were rolled into Interest Rate.
- 2018-06-27: Interest Rate swap tenor classification methodology changed.
- 2018-10-17: FX swaps were first included, expanding the covered asset classes.

The source semantics captured by the preflight are:
- Gross notional is a market-facing active-swap snapshot at the end of the reporting period.
- Transaction dollar/ticket volume represents new market-facing trade events over the reporting week.
- A cleared swap counts one of the two post-clearing swaps to avoid double counting.
- Participant categories distinguish registered swap dealers/major swap participants from Others; the current registration list is used and prior editions are not retroactively updated for new registrations.
- Coverage is from currently active CFTC-registered SDRs and can change as SDR participation changes.

These are not a complete representation of global OTC swaps. The reporting-period lag is roughly two and a half weeks, so any future signal must use the actual publication date as its information time and forecast only after conservative availability. Participant classifications and SDR coverage also require point-in-time treatment.

### Why source acceptance remains NOT_ACCEPTED

1. The 2012-12-05 workbook lacks both internal release-date and reporting-period fields; the archive filename alone is not sufficient to establish its vintage.
2. The XLSX parser's 678-file inventory does not include every earlier proposed-version date shown on the official archive page.
3. No archive-wide revision/immutability policy or historical first-publication-vintage archive has been established.
4. The official schedule supports nominal publication times, but actual first-publication timestamps and exceptions are not verified for every historical file.
5. The proposed/current version boundary and later methodology breaks prevent naive concatenation across the full archive.
6. The 2.5-week reporting-period lag materially constrains the economic freshness of any signal.
7. No target-market panel, hypothesis, model or backtest was evaluated in this source-only screen.

The archive HTML hash changed between two retrievals several minutes apart, while all nine overlapping sampled workbook hashes were identical. This short-interval observation does not establish archive immutability or a revision policy.

Do not upgrade `source_acceptance` based on successful downloads, matching recent samples or the current schedule page alone.

## HYPOTHESES / RANKING

No CFTC hypothesis was admitted, preregistered or ranked. The registry was not changed.

The 2026-11-30 daily real-data backtest KPI was already satisfied by the independent OFR collateral-rate-wedge / SOFR tail-dispersion experiment, [run #46330294220](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330294220). This source preflight does not count as a backtest.

## IMPLEMENTATION AND VERIFICATION

### Changes

- `research/cftc_weekly_swaps_source_preflight.py`
  - Corrected the historical Wednesday versus current Monday reporting-period rule.
  - Added explicit one-day holiday-delay handling and fail-closed handling for other weekdays.
  - Added samples for the earliest matched archive workbook and the 2013 proposed/current-era boundary.
  - Recorded the proposed/current archive-version distinction and its data-source implications.
- `research/test_cftc_weekly_swaps_source_preflight.py`
  - Added regression tests for Wednesday, Thursday-delayed, Monday, Tuesday-delayed and unclassified weekdays.
  - Added archive sample-selection coverage for 2012/2013 and the observed 2020 schedule transition.
  - Corrected the synthetic workbook fixture to include the actual Table of Contents sheet.

Code commits:
- [5a0bb5b](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/5a0bb5baf2065b99bb49dbac00b7b29ab2c5d44a) — schedule-aware parser.
- [c46272c](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/c46272cb411fd908e74c306ac216298f3ce7bb51) — schedule regression tests.
- [f5999b3](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/f5999b3d341ab49ec718eb0f86e2e4bb8a342a76) — proposed-version archive sampling and limitation.
- [e809c90](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/e809c9098c730e92603d6972949e022cd0369f10) — proposed-version regression coverage.

### Verified runs

- [Admission guard #46530671472](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46530671472): **219 tests passed, 5 optional-dependency skips**.
- [Final CFTC preflight #46530754862](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46530754862): both preflight and evidence-persistence jobs passed; **7/7 task-specific tests passed**.
- Final manifest persisted at `reports/generated/cftc-weekly-swaps-source-preflight/46530754862/preflight.json`.
- Dispatch was initiated through the authenticated PR #15 control bridge, not a human workflow UI launch.
- No active Actions run remained after the source preflight and evidence persistence completed.

## RESEARCH VS. OPERATIONS

This session produced a more accurate historical publication calendar, exposed a proposed-version metadata gap and prevented a false assumption that the entire archive is a homogeneous, point-in-time dataset. Most effort was source-feasibility and parser/test engineering. No new empirical forecasting result was produced.

## UNVERIFIED / BLOCKED

- Complete coverage of every archive publication, including early proposed-version items not matched by the XLSX filename parser.
- Archive-wide revision and immutability policy.
- Per-report first-publication timestamps and all holiday/emergency exceptions.
- Point-in-time stability of participant categories and SDR participation.
- A defensible target-market panel and a materially novel predictive question.

## NEXT

1. Do not admit or backtest a hypothesis on the full CFTC archive as one homogeneous series.
2. If the source remains valuable, first define an explicit proposed/current version boundary and methodology-regime map; reconcile all archive-listed dates against actual downloadable files.
3. Use only fields with stable, documented definitions within a frozen regime, and establish conservative publication availability before aligning any target.
4. Establish target-series coverage and novelty before creating a difficulty-adjusted preregistration/timebox.
5. If the remaining vintage, revision and target-alignment blockers cannot be resolved within a bounded source-only cycle, record the candidate as INCONCLUSIVE/INFEASIBLE and move to a materially different source/mechanism.

**Operating conclusion:** this session removed a real historical-calendar error and exposed additional archive-vintage limitations. It did not establish source acceptance or a predictive edge.
