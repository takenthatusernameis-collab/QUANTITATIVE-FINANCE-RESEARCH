# CFTC Weekly Swaps post-2018 FX ticket-panel source preflight

- **Source task ID:** QFR-SOURCE-CFTC-WEEKLY-SWAPS-POST2018-FX-TICKETS-2026-12-02
- **Candidate hypothesis ID:** QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01
- **Status:** ACTIVE — source preflight only; source NOT ACCEPTED; candidate IDEA / NOT ADMITTED.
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
