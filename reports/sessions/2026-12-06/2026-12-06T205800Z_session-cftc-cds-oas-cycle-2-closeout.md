# CFTC CDS turnover → corporate OAS source screen — Cycle 2 closeout

**Date:** 2026-12-06  
**Task:** `QFR-SOURCE-SCREEN-2026-12-06-CFTC-CDS-TURNOVER-OAS`  
**Status:** CLOSED — INCONCLUSIVE/INFEASIBLE; candidate remains IDEA — NOT ADMITTED. Two of two substantive cycles consumed.

## Executive disposition

Cycle 2 screened materially different target constructions and rechecked the official terms evidence. No target passed the combined legal-use, history, frequency and point-in-time requirements. The CFTC feature source also remains NOT ACCEPTED because historical workbook schema and immutable publication-vintage continuity were not established in Cycle 1.

The exact candidate is closed. This is a source-feasibility conclusion, not a performance rejection. No hypothesis was admitted, no model/backtest was run, no workflow or bridge command was dispatched, and no credentials, permissions or scheduled automations were changed.

## Cycle 2 target-source screen

1. **FRED BAA10Y / Moody's Baa less Treasury:** rejected as a usable repository target. FRED's current series page states that the spread is calculated from Moody's Seasoned Baa corporate-bond information and reproduces Moody's restrictions against copying, reproduction, repackaging, transmission, redistribution, resale or storage for subsequent use without prior written consent. FRED also warns observations are subject to revision. The long daily history does not cure the explicit rights restriction or establish first-release vintages. [FRED BAA10Y](https://fred.stlouisfed.org/series/BAA10Y); [FRED table data](https://fred.stlouisfed.org/data/BAA10YM).
2. **FINRA TRACE enhanced historical:** not a free/open alternative. FINRA's own historical-data document states enhanced historical corporate-bond data are available for a fee through contractual agreement, with coverage from TRACE inception subject to a six-month lag. Public TRACE dissemination does not by itself establish an unrestricted, historical aggregate OAS panel. No paid access was pursued. [FINRA TRACE Enhanced Historical Data](https://www.finra.org/sites/default/files/TRACE_Enhanced_Historical_Data.pdf).
3. **ICE BofA OAS through FRED:** Cycle 1 already established only three years of current observations and ICE Data Indices licensing/internal-use restrictions. No new evidence changes that disposition.
4. **Federal Reserve HQM corporate par-yield curves:** FRED category listings show monthly series from 1984 onward, not the daily/weekly corporate OAS target required by this frozen design. The screen did not establish a suitable high-frequency spread-volatility target, exact point-in-time publication/vintage behavior or a clear right to redistribute source observations. This is not a defensible substitute without a materially different monthly hypothesis and separate source/novelty review. [FRED corporate-bond series catalogue](https://fred.stlouisfed.org/categories/32348?t=bonds).
5. **Corporate-bond ETF prices/NAVs:** these are not corporate credit spreads. Substituting ETF excess-return or price volatility would change the target and economic question; it cannot be silently relabelled as OAS. Any such design requires a new candidate identity, explicit instrument universe, distribution-adjustment policy, source terms, and a fresh novelty/timebox review.

## Feature source status retained from Cycle 1

The CFTC Weekly Swaps Report documents CDS market-facing dollar and ticket volume, but those measures are turnover/activity—not signed protection demand or net risk transfer. The ordinary publication lag, reporting interruptions, SDR coverage transitions, potential product/grade schema changes and archive-vintage immutability remain unresolved. The 2026-11-30 workbook bytes and cross-era schema were not inspected. Therefore `feature_source_acceptance=NOT_ACCEPTED`.

## Final source disposition

| Gate | Result |
|---|---|
| CFTC CDS feature definitions | Documented, but not historically/schema/vintage accepted |
| CFTC complete weekly history and stable dimensions | NOT ACCEPTED |
| ICE BofA OAS target | NOT ACCEPTED — restricted and insufficient current history |
| Moody's Baa spread target | NOT ACCEPTED — explicit use restrictions and revisions |
| FINRA TRACE enhanced historical target | NOT ACCEPTED — fee/contract route |
| HQM monthly corporate yield curves | NOT ACCEPTED for frozen daily/weekly target |
| Public ETF proxy | Not the specified credit-spread target |
| Overall source acceptance | NOT ACCEPTED |
| Hypothesis admission / preregistration / model / backtest | NOT AUTHORIZED / NOT DONE |

## Closure and re-entry

- Both substantive source-screen cycles are consumed; close the exact candidate as INCONCLUSIVE/INFEASIBLE.
- Do not retry the inaccessible CFTC XLSX under this task, use ICE/Moody's data as open, or relabel TRACE enhanced as free.
- Re-entry requires a materially different, documented public target source with usable terms, adequate history/frequency, point-in-time publication/vintage evidence and a clear post-publication alignment. A changed target such as ETF excess-return volatility requires a new candidate ID and independent novelty review.
- Preserve the CFTC feature findings; do not infer that the economic mechanism was rejected.
- Advance the durable candidate pipeline and replenish it comparatively. Do not close the parent pipeline or manufacture reserves.
- Daily real-data backtest target for 2026-12-06 remains unmet: source screening is not a backtest.

## Verification and boundaries

Evidence was checked against public source pages and FINRA's own historical-data document. This was a read-only source screen. No raw licensed observations were downloaded or retained. No paid service, new runner, workflow, bridge command, credential, permission or automation change was used.
