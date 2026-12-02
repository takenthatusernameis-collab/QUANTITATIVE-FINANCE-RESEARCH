# December 2 wake-up — CFTC Weekly Swaps FX ticket-panel source preflight

**Date:** 2026-12-02  
**Final exact-SHA source run:** [#46794998178](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794998178)  
**Source commit:** 3fbc196943073b65f95b0cfdc1bcc846899042f4  
**Durable manifest:** [preflight.json](../../generated/cftc-weekly-swaps-source-preflight/46794998178/preflight.json)  
**Final disposition:** PROVISIONAL SOURCE FEASIBILITY — SOURCE NOT ACCEPTED FOR MODEL USE.

## Summary

The source-only task completed its second and final bounded cycle. The exact-SHA workflow completed successfully, persisted its metadata manifest, and produced a SAMPLE_ONLY evidence tier. The candidate remains IDEA / NOT ADMITTED because the archive-wide first-appearance/revision policy and exact 2025 catch-up first-publication chronology remain unresolved, and no independent broad FX spot target panel has been accepted.

The December 2 daily empirical minimum was already met by the separate CFTC TFF top-four breadth / VIX backtest [#46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). This source preflight did not count as a backtest.

## Source and panel findings

- Official CFTC archive: 678 report files; 416 publication labels from 2018-10-17 onward.
- Latest archive label: 2026-11-30 (two days old at execution).
- Archive-page SHA-256: 1612d8ad46d29683429e0aaeb5cdf524f7c5007dee70c12668530a73459547d9.
- Seven representative standard workbooks passed all five-week worksheet-3 FX ticket-panel checks. The panel contains five Friday reporting dates and Total FX / Cleared / Uncleared counts; all values were finite and non-negative, Total FX was positive, and cleared plus uncleared reconciled to total within one ticket.
- All seven standard workbooks' Release Date fields matched archive labels and Reporting Period As Of matched the documented schedule.
- First complete panel in the contiguous 2018 transition sample: report date 2018-11-21, with reporting dates 2018-10-12 through 2018-11-09. The 2018-10-17 report had no Total FX row in worksheet 3; earlier transition panels had missing FX cells.
- The only post-2018 archive gap greater than 14 days was 42 days, from 2018-12-26 to 2019-02-06, matching the documented appropriations interruption. The first complete sampled post-shutdown panel was report date 2019-03-06, covering 2019-01-25 through 2019-02-22.
- Eight 2025 catch-up archive labels, 2025-10-06 through 2025-11-24, were identified and excluded from standard acceptance samples. Diagnostic workbooks from 2025-11-17 through 2025-12-29 had structurally valid panels. The 2026-01-05 standard sample covered five reporting weeks from 2025-11-21 through 2025-12-19. These checks do not prove the first-publication time of the catch-up vintages.
- No unexplained post-2018 archive gap was found.

## Engineering corrections

Two initial exact-SHA attempts exposed defects before a valid source disposition:

1. The first deterministic run used string dates in a fixture that exercised a datetime-only parser path. The parser/fixture contract was corrected and regression coverage added.
2. The next source execution exposed a KeyError when a structurally invalid FX panel returned an incomplete result schema. The parser now returns a stable fail-closed schema for missing worksheet/row cases; acceptance checks use safe lookups. Regression tests cover the missing Total FX row.

Further corrections separated transition diagnostics from standard acceptance samples, kept the 2018 FX panel wash-in and 2019 shutdown recovery out of the acceptance sample set, and excluded 2025 catch-up report labels from standard samples. The 2026-01-05 sample was chosen so its five reporting weeks are after the 2025 interruption window.

Final repository admission CI [#46794933128](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794933128) passed 388 tests (10 skipped). The source workflow's deterministic preflight tests also passed before source retrieval.

## Why the source is not accepted

- Full first-appearance vintages have not been reconstructed across all overlapping archive reports, so current-vintage workbooks do not yet establish historical point-in-time availability or revisions.
- The exact first-publication chronology for the 2025 catch-up remains unresolved.
- No independent broad FX spot target panel has been accepted.
- The CFTC report's roughly 2.5-week reporting lag is material and must be preserved in any future feature-availability rule.
- The report covers market-facing swaps reported to participating SDRs, not the entire global OTC swaps market; Total FX is not a pure FX-swaps series.

The final manifest records execution_status=COMPLETED, source_evidence_tier=SAMPLE_ONLY, source_acceptance=NOT_ACCEPTED and no execution errors. This is provisional technical source feasibility, not admission to modeling.

## Closure

Both bounded cycles are consumed. No timebox extension, model implementation, backtest, strategy, PnL or trading decision is authorized. The candidate remains IDEA / NOT ADMITTED.

Any future work requires a separately scoped and timeboxed first-vintage audit and independent FX target-source acceptance. If a provider or data definition fails, implement a materially different replacement in that same session or close it; do not repeat the same route unchanged.
