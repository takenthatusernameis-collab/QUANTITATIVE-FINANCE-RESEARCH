# Closed source task — Federal Reserve H.10 FX target panel

- **Task ID:** QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01 (target-source dependency)
- **Task file:** [FED-H10-FX-TARGET-PANEL-SOURCE-PREFLIGHT.md](../tasks/FED-H10-FX-TARGET-PANEL-SOURCE-PREFLIGHT.md)
- **Closed:** 2026-12-02
- **Cycle budget:** 2/2 substantive cycles consumed
- **Disposition:** **PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED FOR TARGET CONSTRUCTION**
- **Hypothesis:** IDEA / NOT ADMITTED

## Execution record

1. **Bounded source/documentation screen:** [run #46796809004](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46796809004). Twenty structural/source checks passed across seven representative release pages and the 2026-08-10 / 2026-08-12 correction pair. This authorized the full-archive cycle; it did not accept the source.
2. **Full archive reconstruction:** [run #46805748006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46805748006). The preflight and evidence-persistence jobs succeeded; 22 dedicated H.10 tests passed. The durable [manifest](../reports/generated/fed-h10-fx-target-panel-source-preflight/46805748006/preflight.json) records `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`, `source_evidence_tier=PROVISIONAL_FIRST_RELEASE_ARCHIVE`, and `first_vintage_integrity=UNRESOLVED`.
3. **Post-run code hardening:** the admission guard [#46806310590](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46806310590) passed 413 tests with 10 skipped. It narrowed scheduled-delay notice matching and corrected the changed-observation-date summary. The full archive was not rerun after these code-only changes.

## What the corrected archive established

- **419/419** expected weekly archive pages found.
- **2,095/2,095** weekday observation dates present.
- **22** common eligible currencies; the Venezuelan bolivar remains diagnostic-only.
- **46,090** long-panel rows.
- **23** changed currency values in the preserved all-currency correction pair; the raw overlap audit identifies one changed observation date, 2026-08-03.
- All detected page-header mismatches were explained under the narrow schedule / exact-reporting-week / Last-Update / exclusively non-panel-notice rule.

The first full-archive attempt [#46804639403](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46804639403) initially missed two weeks because it treated later page-header update dates as publication dates. The official [2019-02-25](https://www.federalreserve.gov/releases/h10/20190225/), [2020-01-06](https://www.federalreserve.gov/releases/h10/20200106/), [2020-01-13](https://www.federalreserve.gov/releases/h10/20200113/) and [2020-01-20](https://www.federalreserve.gov/releases/h10/20200120/) pages retain the expected reporting weeks, while their current headers and Last Update fields show February 27, 2019 or January 30, 2020. The official [H.10 announcement feed](https://www.federalreserve.gov/feeds/H10.html) scopes the later changes to dollar indexes, not the bilateral FX target panel. The corrected parser preserves both the archive URL date and the current page-header/update dates. January 20, 2020 was a Federal holiday, so the first scheduled publication date is January 21.

Dollar-index-only and VEF-only corrections remain in the notice audit but do not require separate correction pages for the bilateral target panel. All-currency and unresolved H.10 corrections still require page retrieval and first-vintage reconciliation.

## Why the source was not accepted

### 1. Unresolved first-release revision

The current [2019-02-11 H.10 page](https://www.federalreserve.gov/releases/h10/20190211/) reports Last Update **2019-03-21**. The official H.10 announcement feed states that historical data in the February 11 H.10 release were corrected on **2019-03-25**. The archive does not expose a separately verifiable original bilateral page or a complete correction-scope record. The original first-release values therefore cannot be certified. This alone blocks first-vintage acceptance.

### 2. Unexplained all-currency no-data observation

All eligible currencies are ND on **2020-11-27**. The [official November 2020 Board calendar](https://www.federalreserve.gov/newsevents/2020-november.htm) documents the Thanksgiving Day closure and rescheduling of releases scheduled for November 26, but does not establish why the H.10 bilateral rates themselves are absent on November 27. That date remains unresolved.

### 3. Historical closure calendar not fully ingested

The manifest's strict checks flag the **2018-12-26** release shift and seven all-currency ND dates outside federal holidays. Official Board calendars explain the 2018-12-05 and 2018-12-24 closures, the 2019-01-14 and 2019-02-20 Board closures recorded in the source manifest, the 2020-12-24 closure, and the 2021-01-20 Board holiday. The [2018 December](https://www.federalreserve.gov/newsevents/2018-december.htm), [2020 December](https://www.federalreserve.gov/newsevents/2020-december.htm) and [2021 January](https://www.federalreserve.gov/newsevents/2021-january.htm) calendars provide the historical evidence. The 2018-12-24 calendar explicitly says the releases scheduled that day were moved to December 26. The preflight does not yet ingest all historical monthly calendars, so its manifest remains conservative; November 27, 2020 is still unexplained.

### 4. Correction-summary reporting defect

The persisted manifest's raw `overlap_events` and `changed_observation_count=1` identify one actually changed date, **2026-08-03**, with 23 currency values. Its pre-fix `preserved_primary_corrections.changed_observation_dates` list also included unchanged dates from the same weekly page. The post-run code fix filters this list to overlaps with nonzero changed-currency counts. The immutable manifest was not rewritten and the full archive was not rerun.

## Final decision and next action

The H.10 target source is **NOT ACCEPTED**. The CFTC Weekly Swaps feature source is independently still SAMPLE_ONLY / NOT ACCEPTED. The joint hypothesis remains **IDEA / NOT ADMITTED**; no model, backtest, PnL or trading decision is authorized.

The source task is closed after its two authorized cycles. Do not retry the same archive route or relax frozen acceptance criteria. Any alternative first-vintage recovery or FX target architecture requires a new task identity, materially different source route, and explicit timebox.

The 2026-12-02 daily empirical-production minimum was already satisfied by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747), so no duplicate backtest was launched.
