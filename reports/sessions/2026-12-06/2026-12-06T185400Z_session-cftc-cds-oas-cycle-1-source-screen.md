# CFTC CDS turnover → corporate OAS source screen — Cycle 1

**Date:** 2026-12-06  
**Task:** `QFR-SOURCE-SCREEN-2026-12-06-CFTC-CDS-TURNOVER-OAS`  
**Status:** SCREENING — UNADMITTED; one of two substantive cycles consumed.

## Executive disposition

The CFTC feature concept remains worth a bounded second source screen, but is not yet accepted. The official archive and definitions support a weekly market-facing CDS activity measure, with meaningful reporting and coverage breaks. Historical XLSX schema/vintage continuity remains unverified.

The proposed corporate OAS target failed the legal/history gate on the two obvious FRED routes. ICE BofA OAS is now only three years deep and is licensed for internal use with redistribution prohibited absent written approval. The long-history Moody's Baa spread carries explicit restrictions on copying, transmission, redistribution and storage without prior written consent. Neither can be treated as open public data simply because FRED provides observations.

No hypothesis was admitted, no model/backtest was run, no data artifact was retained, and no workflow/bridge/permission changes were made.

## CFTC feature-source evidence

Official sources reviewed:

- [Weekly Swaps Report landing page](https://www.cftc.gov/MarketReports/SwapsReports/index.htm)
- [Archive](https://www.cftc.gov/MarketReports/SwapsReports/Archive/index.htm)
- [Explanatory Notes](https://www.cftc.gov/MarketReports/SwapsReports/ExplanatoryNotes/index.htm)
- [Release Schedule](https://www.cftc.gov/MarketReports/SwapsReports/ReleaseSchedule/index.htm)

Findings:

1. The archive documents the proposed weekly report beginning 2012-11-14. The proposed version used voluntary submissions and external sources, not SDR data. Certain participants began reporting under Part 45 on 2013-01-01; initial SDR-based reports included the credit asset class. The proposed period must not be silently concatenated with the later SDR-based series.
2. Current landing-page documentation exposes CDS-specific transaction dollar-volume and ticket-volume tables. Dollar volume is the combined USD notional of new market-facing trade events during the reporting week; ticket volume is the count of such events. All price-forming trades are included. Known affiliated-party transactions are excluded; for cleared trades only one side of the clearing transformation is counted; duplicate-screening methods are applied.
3. These measures describe market-facing turnover, not signed protection buying, net risk transfer, directional positioning or a pure hedging-demand measure. Any economic interpretation must remain cautious.
4. Current explanatory notes say the report uses all currently active registered SDRs: CME Group SDR, DTCC Derivatives Repository and ICE Trade Vault. The notes state that prior editions are not retroactively updated when additional persons register as SD/MSPs. Product categories may be combined into “Other” for anonymity and may not be consistent across tables.
5. The ordinary publication is Monday 3:30 p.m. ET. The reporting week ends Friday 2.5 weeks before publication; holidays can delay releases. The archive exposes actual publication dates. It documents the 2018-12-22 through 2019-01-26 government-funding interruption. The CFTC's 2025 notice documents the 2025-10-01 through 2025-11-12 interruption and chronological catch-up beginning 2025-11-14 at increased frequency.
6. CFTC's page also says Bloomberg SDR operated 2014-05-12 through 2018-08-13 in its explanation of real-time public reporting. The reviewed documentation does not establish a direct one-for-one impact on weekly WSR coverage. Do not label this an established weekly-report gap without historical crosswalk evidence.
7. Publication-date archive links are promising for point-in-time reconstruction, but the inspected HTML does not prove that the linked workbooks are immutable first-release vintages or disclose correction/revision history. The 2026-11-30 archive link resolves to an XLSX, but the available web reader and container download path could not retrieve the bytes. No XLSX hash, sheet schema, CDS grade dimensions, full history, or annual cross-era parse was obtained.

**Feature source status: NOT ACCEPTED.** The current public definitions are promising, but full historical schema, exact CDS dimension continuity, publication-vintage integrity, and coverage reconstruction remain open.

## Corporate OAS target-source evidence

### ICE BofA OAS via FRED

FRED series notes for the US High Yield OAS and US Corporate OAS state that from April 2026 the series contains only three years of observations. The notes identify ICE Data Indices, LLC as source and state that ICE data are licensed, for internal use only, and may not be published, distributed or furnished to third parties without prior written approval. The notes also prohibit reproduction without prior written permission.

Consequences: insufficient long history for this candidate's intended weekly sample and no established right to retain/redistribute raw target data in this public research repository.

### Moody's Baa spread via FRED

FRED's daily BAA10Y series spans 1986-01-02 onward and is calculated as Moody's Seasoned Baa corporate bond yield less the 10-year Treasury constant-maturity yield. However, the series notes reproduce Moody's terms prohibiting copying, reproduction, repackaging, further transmission, transfer, dissemination, redistribution, resale or storage for subsequent use without Moody's prior written consent. FRED also says observations are subject to revision.

Consequences: long history does not cure the licensing restriction or establish first-release vintages. This is not a legally cleared public substitute.

### FINRA TRACE

FINRA materials describe enhanced historical TRACE data as fee-based/contractual. Public TRACE dissemination does not by itself establish an unrestricted, long-history daily aggregate OAS target. No paid access, credential request or terms workaround was pursued.

**Target source status: NOT ACCEPTED.** No sufficiently long, daily, legally usable public corporate OAS target was established in Cycle 1.

## Sample feasibility and unresolved questions

The CFTC's normal reporting lag is substantial: the underlying reporting week ends 2.5 weeks before the Monday publication. A usable target window must begin strictly after actual publication, not after the reference week. Missing publications, delayed holidays and catch-up releases must be mapped from actual archive dates. The exact non-overlapping weekly target count cannot be defensibly calculated until the report archive's complete release calendar, CDS schema and target history are machine-reconstructed.

The current task has one substantive cycle remaining. Cycle 2 should investigate a materially different public/official target construction and its terms/history/vintage properties. Do not repeat the failed workbook download or treat ICE/Moody's licensed data as open. If no target passes by the two-cycle cap or the hard expiry (2026-12-08T13:05:41Z), close this candidate INCONCLUSIVE/INFEASIBLE, not as a performance rejection.

## Repository changes

- Updated the task file with this Cycle 1 disposition.
- Updated the active queue to show one of two cycles consumed.
- No workflow, bridge, credentials, permissions, preregistration, model or backtest changes.
- No scheduled automation changes.
