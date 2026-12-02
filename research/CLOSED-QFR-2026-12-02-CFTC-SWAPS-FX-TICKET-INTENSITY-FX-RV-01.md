# Closed source feasibility: CFTC Weekly Swaps FX ticket intensity

- **Candidate hypothesis ID:** QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01
- **Source task ID:** QFR-SOURCE-CFTC-WEEKLY-SWAPS-POST2018-FX-TICKETS-2026-12-02
- **Final disposition:** PROVISIONAL SOURCE FEASIBILITY — SOURCE NOT ACCEPTED FOR MODEL USE.
- **Candidate status:** IDEA / NOT ADMITTED.
- **Cycles:** 2/2 substantive cycles consumed.
- **Final exact-SHA run:** [#46794998178](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794998178)
- **Source commit:** 3fbc196943073b65f95b0cfdc1bcc846899042f4
- **Durable manifest:** [preflight.json](../reports/generated/cftc-weekly-swaps-source-preflight/46794998178/preflight.json)
- **Post-change admission CI:** [#46794933128](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794933128), 388 tests passed, 10 skipped.

## Evidence supporting provisional source feasibility

- The official CFTC archive returned 678 report files, of which 416 were dated 2018-10-17 or later. The latest archive label was 2026-11-30.
- Seven representative standard workbooks passed worksheet-3 five-week FX ticket-panel validation, Release Date/archive-label checks, Reporting Period As Of checks and cleared-plus-uncleared reconciliation. The maximum absolute identity error was one ticket.
- The first complete five-week FX ticket panel in the contiguous 2018 transition sequence appeared in the 2018-11-21 report and covered 2018-10-12 through 2018-11-09. The 2018-10-17 report had no Total FX row in worksheet 3; earlier panels had missing FX cells.
- The 42-day archive gap from 2018-12-26 to 2019-02-06 is explained by the documented 2018–2019 federal appropriations interruption. The first complete sampled post-interruption panel was in the 2019-03-06 report.
- Eight 2025 catch-up archive labels from 2025-10-06 through 2025-11-24 were identified and excluded from standard samples. Diagnostic panels from 2025-11-17 through 2025-12-29 were structurally valid, and the 2026-01-05 standard panel covered 2025-11-21 through 2025-12-19.

## Why source acceptance is withheld

1. The source's archive-wide first-appearance/revision policy has not been reconstructed across all overlapping archived report vintages. Current-vintage archive files do not establish what was first available at each historical publication time.
2. The exact first-publication chronology through the 2025 catch-up period remains unresolved. The archive labels and later overlapping panels are not enough to assign every observation's first usable information time.
3. No independent broad FX spot target panel has been accepted. Source and target must be admitted separately.
4. The CFTC report's approximately 2.5-week reporting lag materially limits timeliness. Any future feature must be aligned to actual publication time and only become available after the first full subsequent FX market-session close.
5. The report covers market-facing swaps reported to participating SDRs, not the entire global OTC swaps market; Total FX is an FX-products aggregate, not a pure FX-swaps series.

The manifest records execution_status=COMPLETED, source_evidence_tier=SAMPLE_ONLY, source_acceptance=NOT_ACCEPTED and no execution errors. This is a successful bounded source screen, not a source acceptance or forecasting result.

## Closure boundary and successor gate

Both bounded cycles are consumed; no timebox extension is authorized. No target, model, backtest, strategy, PnL or trading decision was performed. The December 2 daily empirical minimum was independently satisfied by [CFTC TFF top-four breadth / VIX backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747).

Any future attempt must be separately scoped and timeboxed. Before this candidate can be admitted, a complete point-in-time first-vintage audit and an independent broad FX spot target-source acceptance are required. If either source proves unsuitable, select a materially different source rather than retrying the same route unchanged.
