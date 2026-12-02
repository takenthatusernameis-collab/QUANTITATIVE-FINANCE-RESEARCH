# Session report — H.10 FX target-panel source disposition

**Date:** 2026-12-02  
**Repository:** [QUANTITATIVE-FINANCE-RESEARCH](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)  
**Final task disposition:** CLOSED — PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED FOR TARGET CONSTRUCTION  
**Cycle budget:** 2/2

## Executive result

The corrected full archive reconstruction retrieved all expected H.10 weekly pages and all weekday observations, but it did **not** establish first-release integrity for the complete bilateral FX panel. The source remains **NOT ACCEPTED**. The CFTC feature source is also still not accepted, so the joint FX ticket-intensity hypothesis remains **IDEA / NOT ADMITTED**. No model, backtest, PnL or trading decision was run from these sources.

## Work completed

### 1. Bounded preflight and full archive

- Bounded exact-SHA preflight: [#46796809004](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46796809004), 20 structural/source checks passed.
- Initial full archive attempt: [#46804639403](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46804639403). It completed technically but appeared to miss two weeks because it treated current page-header dates as first-publication dates.
- Corrected full archive: [#46805748006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46805748006). Preflight and evidence persistence both succeeded; 22 dedicated H.10 tests passed.
- Persisted manifest: [preflight.json](../../generated/fed-h10-fx-target-panel-source-preflight/46805748006/preflight.json).

The final archive manifest records:

| Measure | Result |
|---|---:|
| Expected weekly releases | 419 |
| Found weekly releases | 419 |
| Expected weekday dates | 2,095 |
| Observed weekday dates | 2,095 |
| Common eligible currencies | 22 |
| Long-panel rows | 46,090 |
| Corrected currency values | 23 |
| Source acceptance | NOT_ACCEPTED |
| First-vintage integrity | UNRESOLVED |

### 2. Archive-header correction

The official [2019-02-25 page](https://www.federalreserve.gov/releases/h10/20190225/) reports the February 18–22 week but its current header and Last Update show February 27. The official [2020-01-06](https://www.federalreserve.gov/releases/h10/20200106/), [2020-01-13](https://www.federalreserve.gov/releases/h10/20200113/) and [2020-01-20](https://www.federalreserve.gov/releases/h10/20200120/) pages similarly retain their respective reporting weeks while the current header and Last Update show January 30.

The [H.10 announcement feed](https://www.federalreserve.gov/feeds/H10.html) scopes the February 27, 2019 and January 30, 2020 updates to dollar-index series. The bilateral rates are outside those correction scopes. The corrected parser therefore retains the schedule-derived first-publication date only when:
- the archive URL is within the bounded Monday–Wednesday probe;
- all five reporting dates exactly match the expected week;
- the page header equals Last Update; and
- every same-date notice is exclusively non-panel.

Both the archive URL date and the current page-header/Last-Update dates remain in the manifest. January 20, 2020 was a Federal holiday, so the first scheduled publication date is January 21.

### 3. Remaining source blockers

**Unresolved 2019 first vintage.** The current [2019-02-11 H.10 page](https://www.federalreserve.gov/releases/h10/20190211/) reports Last Update 2019-03-21. The official H.10 feed says historical data in that release were corrected on 2019-03-25. The current archive does not provide a separately verifiable original bilateral page or a complete correction-scope record. The first-release values cannot be certified.

**Unexplained 2020-11-27 ND.** All eligible currencies are ND on November 27, 2020. The [November 2020 Board calendar](https://www.federalreserve.gov/newsevents/2020-november.htm) documents Thanksgiving Day on November 26 and rescheduling of releases scheduled that day to November 27, but does not explain the missing H.10 bilateral observations on November 27.

**Historical closure calendar gap.** The manifest still flags the 2018-12-26 shift and seven all-currency ND dates outside federal holidays. Official calendars explain the 2018-12-05 and 2018-12-24 closures, the 2019-01-14 and 2019-02-20 Board closures recorded in the manifest, the 2020-12-24 closure, and the 2021-01-20 Board holiday. The [December 2018](https://www.federalreserve.gov/newsevents/2018-december.htm), [December 2020](https://www.federalreserve.gov/newsevents/2020-december.htm) and [January 2021](https://www.federalreserve.gov/newsevents/2021-january.htm) calendars provide the historical evidence. The 2018-12-24 calendar explicitly moves the scheduled release to December 26. The preflight does not yet ingest every historical monthly calendar, and November 27, 2020 remains unresolved.

### 4. Post-run implementation hardening

After the final full-archive run, two audit-only issues were corrected:
- delay notices now apply only to the scheduled Monday or its preceding day, preventing a prior-week closure from explaining a later release;
- the correction summary now lists only observation dates with nonzero changed-currency counts.

The original manifest's raw overlap events and `changed_observation_count=1` show one changed observation date, 2026-08-03, with 23 currency values. The pre-fix preserved-correction date list also included unchanged dates from that weekly page. The immutable manifest was not rewritten and the full archive was not rerun after these code-only changes.

Final code/admission verification: [#46806310590](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46806310590), **413 tests passed, 10 skipped**.

## Decision

The H.10 target source is **NOT ACCEPTED**. The CFTC feature source is independently still SAMPLE_ONLY / NOT ACCEPTED. The joint hypothesis remains **IDEA / NOT ADMITTED**. No model, backtest, PnL or trading decision is authorized.

The task is closed after 2/2 cycles. Any attempt to recover the 2019 first vintage or replace the target source requires a new task identity, a materially different source route and a fresh timebox. The 2026-12-02 daily real-data backtest minimum was already satisfied by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); no duplicate backtest was launched.
