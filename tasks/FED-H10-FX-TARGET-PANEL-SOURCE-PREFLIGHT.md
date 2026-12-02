# Federal Reserve H.10 broad FX reference-rate target-panel source preflight

- **Task ID:** QFR-SOURCE-FED-H10-FX-TARGET-PANEL-2026-12-02
- **Related hypothesis:** QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01
- **Status:** CLOSED — PROVISIONAL SOURCE FEASIBILITY / SOURCE NOT ACCEPTED FOR TARGET CONSTRUCTION; hypothesis IDEA / NOT ADMITTED.
- **Difficulty:** LOW.
- **Timebox start (UTC):** 2026-12-02T02:32:00Z.
- **Maximum substantive cycles:** 2.
- **Implementation deadline (UTC):** 2026-12-03T02:32:00Z.
- **Final conclusion deadline (UTC):** 2026-12-04T02:32:00Z.
- **Expiry rule:** At expiry close unresolved work as INCONCLUSIVE/INFEASIBLE; no silent extension.

## Objective

Screen the Federal Reserve Board's archived H.10 weekly release pages as an independent, broad daily FX reference-rate target panel for the CFTC Weekly Swaps ticket-intensity candidate. This is a materially different source from the CFTC feature source and must be accepted separately.

The H.10 weekly release reports daily noon buying rates in New York for major currencies against USD. The official About page states that each weekly release contains the previous business week's daily bilateral exchange rates and that past releases are not revised. The release-date page states that the weekly report is released Mondays at 4:15 p.m. ET, shifted to the following business day when Monday is a Federal holiday. Individual correction notices exist and must be preserved rather than silently overwritten.

## Frozen source-only scope

1. Verify the official H.10 About, Release Dates and announcements pages, including noon-rate semantics, previous-week coverage, Monday 16:15 ET publication and holiday shifts.
2. Parse representative archived release pages spanning 2018–2026: 2018-12-17, 2019-03-11, 2020-12-14, 2022-12-12, 2024-01-08, 2025-12-01 and 2026-11-30.
3. Parse the 2026-08-10 original release and 2026-08-12 correction release. Reconcile the August 3 observation changes against the official correction notice. Preserve both original and corrected values.
4. Normalize starred source quotes to currency units per USD by inversion. Preserve ND as missing; never impute zero. Retain the Venezuelan bolivar as a diagnostic series but exclude it from the primary eligible panel pending unit/regime review.
5. Report currency count, five daily dates per release, missingness, common eligible-currency coverage, page hashes and release-date consistency.
6. Establish the target timing rule: for a CFTC report published Monday at 15:30 ET, exclude the same-day H.10 noon rate; begin with the first H.10 observation date strictly after the actual CFTC publication date. A five-observation target may span Tuesday–Friday plus the following Monday and be assembled from two later H.10 releases.
7. Do not run a model or backtest. The current task is source feasibility only; full 2018–2026 archive reconstruction and correction-history reconciliation are a separate second-cycle decision if the bounded samples pass.

## Second-cycle authorization — 2026-12-02

The bounded sample/documentation preflight completed successfully in exact-SHA run [#46796809004](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46796809004), source commit \`5491268c7a08a65e20bfa365ae458a95fcd9c26f\`. All 20 bounded structural/source checks passed, including the seven representative release pages and the 2026-08-10 / 2026-08-12 correction pair. This satisfies the frozen trigger for considering the second cycle; it does not accept the full target source.

The second cycle is authorized as a full archive reconstruction, not another unchanged sample probe:

### Official archive-page header overwrites: 2019 and 2020

The first full-archive run (#46804639403) completed technically but treated several page-header update dates as actual first-publication dates. The official archive demonstrates why that is unsafe:

- The 2019-02-25 archive URL reports the week of February 18–22, but its current header and Last Update both say February 27. The February 27 H.10 notice limits the correction to dollar indexes.
- The 2020-01-06, 2020-01-13 and 2020-01-20 archive URLs each retain their own expected reporting week, while the current page headers and Last Update fields say January 30. The January 30 H.10 notice limits the corrections to the Broad and EME dollar indexes.
- The January 20, 2020 scheduled release was a federal holiday; under the verified H.10 publication rule, the first scheduled publication date is Tuesday January 21, not January 20.

The full-archive parser now keeps four dates distinct: requested archive URL date, inferred first-publication date under the official Monday/holiday schedule, current page-header date, and Last Update. It may retain the scheduled first-publication date only when the page is inside the bounded weekly probe, the five reporting dates exactly match the expected week, the page header equals Last Update, and every same-date notice is non-panel. All dates, notice classifications and page hashes remain in the manifest. A prior-week closure notice must not explain a later scheduled release.

Dollar-index-only and VEF-only notices remain in the correction audit but do not require separate pages for the bilateral primary panel. All-currency and unresolved H.10 corrections still require page retrieval and first-vintage reconciliation.


Implementation correction: the first exact-SHA full-archive attempt [#46802255762](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46802255762) failed before archive enumeration because the current H.10 landing page no longer exposes the historical release-date calendar as a parseable table. The original route is retired for this task; do not retry it unchanged. The replacement is the official Board monthly event-calendar archive, independently confirmed to list H.10 dates in its Statistical Releases section (for example, November 2018 and November 2026). The new parser has deterministic coverage for the November 2018 duplicate-announcement/holiday month, invalid dates, missing H.10 rows and year-boundary month enumeration. Its repository admission CI [#46802735957](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46802735957) passed before the next exact-SHA source run.
- Keep the target observation schedule bounded at 2018-11-26 through 2026-11-30, but retrieve official release pages through `min(end_monday + 7 calendar days, retrieval_as_of_date)` so corrections posted just after the final scheduled release are not missed. Record the as-of date and lookahead end; later-week observations outside the target window remain out of the panel.

- Exact control-PR #15 command: \`/qfr-reconstruct-fed-h10-fx-target-panel-archive\`.
- Weekly reporting schedule: 2018-11-26 through 2026-11-30. The original H.10 `default.htm` landing page did not expose a historical release-date archive (first full-archive attempt [#46802255762](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46802255762) failed explicitly with `official H.10 release-date calendar yielded no dates`). This is a route/implementation failure, not source rejection. The same session replaced it with the Board's official monthly `newsevents/YYYY-month.htm` calendars, parsing the exact H.10 dates from each month's Statistical Releases section; every listed H.10 release page is then fetched and matched to its five reporting dates. The monthly calendar pages and each release page are SHA-256 recorded. Correction dates are reconciled separately against the official H.10 announcements feed.
- Parse the official H.10 correction/delay feed; classify DDP-only, dollar-index-only, VEF-only, all-currency and unresolved corrections separately.
- Preserve the earliest archived page for each observation date, compare overlapping correction releases, and record every page SHA-256 and Last Update date.
- Emit a compressed normalized first-release panel and a separate compressed correction-difference table as workflow artifacts; persist only the auditable metadata manifest in the repository.
- Acceptance requires complete weekly and weekday coverage, at least 18 common eligible currencies, explained release shifts, no unmapped country rows, reconciled first-vintage corrections, and an explicit pass for every page-header mismatch. A page-header mismatch is acceptable only under the official-schedule / exact-reporting-week / same-date-exclusively-non-panel-notice rule above. Index-only and VEF-only notices remain documented but do not require separate bilateral correction pages; all-currency and unresolved notices remain fail-closed.
- No forecasting model, backtest, PnL or trading decision is authorized by this source-only cycle.

The CFTC feature source remains NOT ACCEPTED, so even an accepted H.10 target panel would not by itself admit the related hypothesis.

## Acceptance gates

- Official documentation and release policy text verified.
- All seven sample release pages return HTTP 200 and their Release Date matches the URL.
- Each sample page contains at least 20 bilateral currency rows and five chronological weekday observations.
- At least 18 eligible non-VEF currencies have complete observations on non-all-ND sample dates.
- Starred USD-per-currency rows are inverted consistently; non-starred currency-units-per-USD rows are preserved.
- ND is preserved as missing and all-currency holiday dates are explicitly identified.
- The August 2026 correction pair shows the announced correction on August 3 while preserving the original and corrected release-page hashes.
- No claim of full target acceptance unless the full archive, release chronology, corrections and daily coverage are reconstructed.

## Timing and interpretation boundaries

H.10 rates are noon buying reference rates in New York, not executable interbank quotes or market closes. The report's roughly one-week publication delay applies to the target observations, not the forecast information set. The same-day H.10 observation precedes the CFTC Monday 15:30 ET release and is excluded from the forward target. A five-session window uses the next five observed H.10 dates after the actual CFTC publication date, with US holidays and ND observations handled explicitly.

The H.10 table reports the euro in place of individual euro-area currencies. The 2019 dollar-index methodology change does not apply to the bilateral currency rows; do not use the dollar indexes as substitutes for bilateral rates. The Venezuelan bolivar is a diagnostic series only until its unit and market-regime comparability are separately justified.

## Required outputs

- Deterministic parser and regression tests.
- Exact-SHA authorized GitHub Actions source preflight and durable metadata manifest.
- Correction-pair and source-timing evidence.
- Final disposition: SAMPLE_ONLY / PROVISIONAL FEASIBILITY, ACCEPTED FOR TARGET CONSTRUCTION, or NOT ACCEPTED.
- Canonical queue, registry and README handoff update.


## Final disposition — 2026-12-02

**CLOSED after 2/2 substantive cycles.** Final exact-SHA full-archive run [#46805748006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46805748006) completed with `execution_status=COMPLETED`, but `source_acceptance=NOT_ACCEPTED` and `first_vintage_integrity=UNRESOLVED`.

The corrected archive reconstruction found all **419/419** expected weekly pages and all **2,095/2,095** weekday observations, with **22** common eligible currencies and **46,090** long-panel rows. It resolved the 2019-02-25 and 2020-01-06/13/20 page-header overwrites by preserving the schedule-derived first-publication date only where the exact reporting week, Last Update and exclusively non-panel correction notice all agree. The January 20, 2020 scheduled release is recorded as January 21 because January 20 was a Federal holiday. Dollar-index-only and VEF-only notices remain in the audit but do not require separate correction pages for the bilateral target panel.

The source is nevertheless **not accepted**:

1. The archived 2019-02-11 page has Last Update 2019-03-21, while the official H.10 announcement feed says historical data for that release were corrected on 2019-03-25. The original pre-correction bilateral values are not recoverable from the current archive; the correction scope is unresolved.
2. All eligible currencies are ND on 2020-11-27, and the official November 2020 calendar does not establish why the H.10 bilateral observations are absent on that date.
3. The manifest's strict calendar checks still flag the 2018-12-26 shift and seven all-currency ND dates outside federal holidays. Official Board calendars explain the December 2018 closures, the 2019-01-14 and 2019-02-20 Board closures, the 2020-12-24 closure and the 2021-01-20 Board holiday; the preflight does not yet ingest all historical monthly calendars, and 2020-11-27 remains unresolved.

The raw overlap audit records **23 changed currency values on 2026-08-03** for the preserved 2026-08-12 all-currency correction. The original manifest's summary list also included unchanged dates from the same weekly page; this was a reporting aggregation defect, not 23 changes across five dates. The post-run code fix now lists only overlap rows with nonzero changes. The delay-notice attribution was also narrowed to the scheduled Monday or its preceding day so a prior-week closure cannot explain a later release. These code-only fixes passed [admission guard #46806310590](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46806310590), with 413 tests passing and 10 skipped. The immutable manifest was not rewritten and the full archive was not rerun after these code-only hardenings.

No model, backtest, PnL or trading decision is authorized. The CFTC feature source is independently still SAMPLE_ONLY / NOT ACCEPTED, so the joint hypothesis remains IDEA / NOT ADMITTED. No third cycle is authorized under this task. Any attempt to recover the 2019 first vintage or replace the H.10 target requires a new task identity, a materially different source route and a fresh timebox.
