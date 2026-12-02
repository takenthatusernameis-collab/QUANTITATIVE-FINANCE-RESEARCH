# CFTC Weekly Swaps post-2018 FX ticket-panel source preflight

- **Source task ID:** QFR-SOURCE-CFTC-WEEKLY-SWAPS-POST2018-FX-TICKETS-2026-12-02
- **Candidate hypothesis ID:** QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01
- **Status:** CLOSED — PROVISIONAL SOURCE FEASIBILITY; SOURCE NOT ACCEPTED FOR MODEL USE; candidate IDEA / NOT ADMITTED.
- **Substantive cycles consumed:** 2/2.
- **Start (UTC):** 2026-12-02T01:53:11Z
- **Difficulty:** LOW
- **Maximum substantive cycles:** 2
- **Implementation deadline (UTC):** 2026-12-04T01:53:11Z
- **Final conclusion deadline (UTC):** 2026-12-04T01:53:11Z
- **Expiry rule:** Close unresolved source feasibility as INCONCLUSIVE/INFEASIBLE at expiry. No extension, model implementation or backtest without a new, materially different source and a new timebox.

## Why this is a replacement, not a retry

The generic 2012–2026 CFTC Weekly Swaps archive screen ran four times on 2026-11-30 and remained NOT_ACCEPTED. It mixed the proposed 2012 report (voluntary/external data, not SDR data) with later current reports and did not inspect the actual five-week FX ticket-count panel. Preserve those manifests; do not repeat that exact screen unchanged.

This replacement narrows the source universe to current reports dated 2018-10-17 or later, when the CFTC says FX was first included. It parses the five-week All Swaps ticket-volume panel and validates its FX rows, report dates, reporting-period dates and arithmetic. It also checks the official release schedule and known interruption windows.

## Candidate research question — not admitted

Weekly CFTC-reported market-facing FX OTC ticket-volume shocks may contain incremental information about next-five-session realized variance of a broad eligible FX spot panel beyond HAR-RV(1,5,22). The primary feature candidate is a log ticket-count shock relative to a trailing 52-report baseline; the uncleared share is a secondary feature. The CFTC Total FX aggregate covers FX products, not FX swaps alone, so do not relabel it as pure FX-swap volume.

Adjacent literature exists on trading volume and FX volatility. This candidate's narrow question is whether a public, low-frequency CFTC OTC ticket-count panel adds point-in-time incremental forecasting information beyond a realized-volatility baseline. No broad novelty claim is made.

## Source and parsing contract

1. Use only the official CFTC archive and current-report files from 2018-10-17 onward.
2. Parse All Swaps worksheet 3, titled Transaction Ticket Volume by Cleared Status, which should contain five consecutive Friday reporting-period dates and rows for Total FX, Cleared and Uncleared.
3. Require finite, non-negative counts; Total FX strictly positive; cleared plus uncleared equal total within one ticket; the last panel date equals Reporting Period As Of; and the workbook Release Date matches the archive publication label.
4. Verify the official release schedule: Monday 15:30 Eastern, one-day federal-holiday delays, and the reporting period ending on the Friday two and a half weeks before nominal publication.
5. Use actual publication date as the information time. Any later forecasting feature is available only after the first full FX market-session close following publication; never use the publication-day close.
6. Exclude the 2012 proposed version and all pre-2018-10-17 observations. Exclude the 2018-12-22 through 2019-01-26 publication interruption. Conservatively exclude 2025-10-01 through 2025-11-24 archive labels until actual first-publication timing through the CFTC catch-up period is reconstructed.
7. Reconstruct first-appearance vintages across overlapping archived reports and quantify revisions. A current-vintage workbook alone is not proof of first-release data.
8. Screen an independent broad FX spot target panel separately. No target source has been accepted by this task.

## Required outputs

- Exact-SHA source-preflight manifest, including archive count, post-2018 coverage, unexplained gaps, 2025 catch-up exclusions, workbook hashes, five-week FX panel values, clearing identities and schedule checks.
- Deterministic parser tests for the five-week date panel, numeric validation and cleared/uncleared reconciliation.
- Independent review of the manifest and source semantics.
- Final disposition by expiry: PROVISIONAL source feasibility, INCONCLUSIVE/INFEASIBLE, or NOT ACCEPTED, with reasons and a canonical successor handoff.

## Safety and research boundaries

- This is a source-only task. No target series, forecasting model, backtest, strategy, PnL or trading decision is authorized.
- The CFTC report's 2.5-week reporting lag is a material limitation, not something to hide with timestamp relabeling.
- The archive's first-release/revision policy remains unverified until overlapping report vintages are reconciled.
- The 2025 publication interruption and catch-up period must not be silently treated as a normal weekly release cadence.
- If the parser, source or availability rule fails, implement a materially different replacement in the same session or close the source task. Do not retry the same route unchanged.
- The December 2 daily empirical minimum was already met by CFTC TFF backtest #46780148747. This source preflight does not count as a backtest.


## Final disposition — 2026-12-02

**Disposition: PROVISIONAL SOURCE FEASIBILITY — NOT ACCEPTED FOR MODEL USE.** Both bounded substantive cycles are complete. The exact-SHA source preflight [run #46794998178](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794998178) completed successfully against source commit 3fbc196943073b65f95b0cfdc1bcc846899042f4. Its durable manifest is [preflight.json](../reports/generated/cftc-weekly-swaps-source-preflight/46794998178/preflight.json).

- The official archive contained 678 report files, including 416 report labels from 2018-10-17 onward. The latest archive label was 2026-11-30, two days old at execution. The archive-page SHA-256 was 1612d8ad46d29683429e0aaeb5cdf524f7c5007dee70c12668530a73459547d9.
- Seven representative acceptance workbooks passed the five-week All Swaps FX ticket-panel checks: five consecutive Friday dates, finite non-negative counts, positive Total FX, cleared-plus-uncleared reconciliation within one ticket, Release Date/archive-label agreement, and Reporting Period As Of agreement with the documented schedule. Maximum absolute clearing-identity difference was one ticket.
- In the contiguous 2018 transition sequence, the 2018-10-17 report had no Total FX row in worksheet 3; subsequent early panels contained missing FX cells. The first complete five-week FX ticket panel in the sampled transition sequence was published 2018-11-21 and covered 2018-10-12 through 2018-11-09.
- The archive's only post-2018 gap exceeding 14 days was 42 days, from 2018-12-26 to 2019-02-06, matching the documented appropriations interruption. The first complete sampled five-week panel after the interruption was in the 2019-03-06 report, covering 2019-01-25 through 2019-02-22.
- Eight 2025 catch-up archive labels, 2025-10-06 through 2025-11-24, were identified and excluded from standard acceptance samples. Diagnostic reports from 2025-11-17 through 2025-12-29 had structurally valid ticket panels, and the 2026-01-05 standard sample covered five reporting weeks from 2025-11-21 through 2025-12-19. These observations do not establish exact first-publication timestamps for the catch-up vintages.
- The manifest reports execution_status=COMPLETED, source_evidence_tier=SAMPLE_ONLY, source_acceptance=NOT_ACCEPTED, and errors=[]. This is a successful bounded source screen, not source acceptance.

**Why the source remains NOT ACCEPTED:** the archive-wide first-appearance/revision policy has not been reconstructed across all overlapping archived report vintages, the 2025 catch-up first-publication chronology remains unresolved, and no independent broad FX spot target panel has been accepted. The report's approximately 2.5-week information lag is also a material feature-availability constraint. Sample-level workbook validity does not establish a point-in-time historical feature panel.

No model, backtest, strategy, PnL or trading decision was authorized or performed. The candidate remains IDEA / NOT ADMITTED. The daily empirical minimum was already met separately by CFTC TFF backtest [#46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747).

No timebox extension is authorized. Any further first-vintage reconstruction or independent FX target-source investigation must be separately scoped and admitted; do not promote this candidate until both information source and target panel are independently accepted.
