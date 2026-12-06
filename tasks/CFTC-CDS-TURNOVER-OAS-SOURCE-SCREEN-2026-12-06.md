# CFTC CDS turnover → corporate credit-spread volatility source screen

Task ID: QFR-SOURCE-SCREEN-2026-12-06-CFTC-CDS-TURNOVER-OAS

Status: SCREENING — UNADMITTED. This is a LOW-difficulty, source-only task, not a hypothesis admission.

Start: 2026-12-06T13:05:41Z
Maximum substantive cycles: 2
Hard expiry: 2026-12-08T13:05:41Z

## Question

Can the official CFTC Weekly Swaps Report provide a sufficiently stable, complete and point-in-time-valid weekly CDS market-facing turnover feature, and can it be paired with a legally usable, historically adequate corporate credit-spread target?

The candidate mechanism is elevated market-facing CDS activity as a proxy for credit-risk transfer/hedging demand, potentially preceding corporate credit-spread volatility. This mechanism is distinct from CFTC futures positioning and Treasury supply studies, but related CDS liquidity and bond-market spillover literature must be reviewed. It remains a candidate, not an established novel discovery.

## Frozen source-screen scope

1. Inspect the official CFTC archive and explanatory notes for CDS-specific dollar/ticket volume definitions, product/grade dimensions, weekly history, schema changes, report revisions and actual publication dates. The ordinary schedule is Monday 3:30 p.m. ET, but holidays and interruptions must be reconstructed from dated publications rather than assumed.
2. Determine whether historical archive editions preserve the exact report vintage available at each release, and document SDR coverage breaks, including Bloomberg SDR's 2014-05-12 to 2018-08-13 operation and the 2025 appropriations interruption.
3. Screen corporate-spread targets independently. Do not assume FRED distribution of ICE BofA OAS grants unrestricted research redistribution or stable point-in-time vintages. Establish source ownership, terms, revision policy, daily history and exact public availability, or identify a genuinely public official alternative.
4. Quantify the maximum possible weekly sample and non-overlapping forward target windows after the CFTC reporting lag (reference week ends 2.5 weeks before normal publication), publication calendar, warm-up and data gaps.
5. Review registry and literature for overlap. Preserve related-hypothesis multiplicity; do not claim novelty merely because the data source differs.

## Acceptance / closure

Feature and target sources are assessed separately. A source is not accepted merely because a web page or recent report is readable. Require documented history, stable definitions, point-in-time publication/vintage evidence, usable terms and sufficient target alignment.

At expiry or after two substantive cycles, close this source-screen task as ACCEPTED FOR PREREGISTRATION REVIEW only if both sources independently pass; otherwise close INCONCLUSIVE/INFEASIBLE with exact evidence and re-entry condition. Do not call source infeasibility a performance rejection.

No hypothesis preregistration, model implementation, empirical backtest, strategy ranking or live trading is authorized by this task. No workflow, bridge command, credential or permission change is authorized. Use public official documentation and available read-only access only; stop on access/terms restrictions.


## Cycle 1 disposition — 2026-12-06

**Cycle 1 consumed: official public-source and terms screen. Candidate remains unadmitted.** See [session report](../reports/sessions/2026-12-06/2026-12-06T185400Z_session-cftc-cds-oas-cycle-1-source-screen.md).

### CFTC feature source — promising structure, not accepted

- The official archive lists weekly publications from the proposed-version launch on 2012-11-14 through the current 2026 archive. The archive explicitly distinguishes the 2012 proposed reports (voluntary/external data) from the SDR-based reporting transition beginning 2013-01-01. Initial SDR-based reports included the credit asset class.
- Official explanatory notes define transaction dollar volume as the combined USD notional of new market-facing trade events reported during the week, and ticket volume as the count of such events. Both exclude known affiliated-party transactions; cleared transactions count only one side; price-forming trades are included. Duplicate screening is applied. These are turnover/activity measures, not net protection buying, directional positioning, or pure hedging demand.
- Current explanatory notes say the report uses all currently active registered SDRs (CME Group SDR, DTCC Derivatives Repository and ICE Trade Vault). The current report's product/grade dimensions and exact historical CDS table schema were not inspected because the linked 2026-11-30 XLSX was inaccessible through the available web reader and container download path. The current landing page confirms CDS-specific dollar and ticket volume tables, with grade breakdowns where available, but not their full historical stability.
- CFTC's current release schedule says normal publication is Monday 3:30 p.m. ET, with reporting week ending Friday 2.5 weeks before publication; holidays can delay a release. The archive records actual publication dates. It also documents no reports during the 2018-12-22 to 2019-01-26 funding lapse. CFTC's 2025 notice documents interruption from 2025-10-01 through 2025-11-12 and chronological catch-up at increased frequency from 2025-11-14. These require date-based reconstruction; a regular weekly index cannot be assumed.
- The CFTC page separately notes Bloomberg SDR operated 2014-05-12 through 2018-08-13 in its discussion of real-time public reporting. The reviewed public documentation does not establish that this is a simple weekly-report coverage gap; its effect on weekly WSR CDS aggregates needs a careful historical crosswalk rather than an assumed correction.
- Archive editions are accessible by publication date, which is promising for preserving publication snapshots, but the inspected HTML does not establish immutable first-release vintages, whether later corrections replace files, or report-specific revision histories. Historical source acceptance therefore remains NOT ACCEPTED.

### Corporate spread target — not accepted

- ICE BofA daily OAS series exposed through FRED now contain only three years of observations beginning April 2026. The FRED notes identify ICE Data Indices as owner and state that the data are licensed, for internal use only, and may not be reproduced or redistributed without prior written approval. This is neither a sufficiently long sample nor a legally cleared public-repository target.
- A longer daily alternative, FRED BAA10Y, runs from 1986 but is calculated using Moody's Seasoned Baa corporate bond information. Its notes explicitly prohibit copying, reproduction, repackaging, further transmission, redistribution or storage for subsequent use without Moody's prior written consent. It also states that observations are subject to revision. It cannot be treated as an open substitute merely because FRED serves a CSV.
- FINRA TRACE is not an established free historical target substitute: FINRA documentation describes enhanced historical data as fee-based/contractual, while public TRACE dissemination does not by itself provide a validated long-history aggregate OAS panel. No paid source, credentials or access restriction workaround was pursued.
- Target source acceptance: NOT ACCEPTED. No genuinely public, legally usable, sufficiently long daily corporate OAS target has yet been established.

### Cycle and next action

- One of two substantive cycles is consumed. No data artifact, source acceptance, hypothesis admission, preregistration, model, backtest or workflow dispatch resulted.
- Cycle 2, if undertaken before the hard expiry, must be a materially different public/official target-source investigation or a defensible public construction with explicit terms, history, vintage and sample feasibility. Do not retry the inaccessible XLSX download or relabel ICE/Moody's licensed series as open data.
- If no target passes by the two-cycle cap or 2026-12-08T13:05:41Z, close this candidate INCONCLUSIVE/INFEASIBLE, preserving the feature-source findings and exact target blocker. This is not a performance rejection.


## Cycle 2 and final disposition — 2026-12-06

**Cycle 2 consumed; task CLOSED — INCONCLUSIVE/INFEASIBLE. Candidate remains IDEA — NOT ADMITTED.** See [Cycle 2 closeout](../reports/sessions/2026-12-06/2026-12-06T205800Z_session-cftc-cds-oas-cycle-2-closeout.md).

- FRED BAA10Y/Moody's: long history, but explicit Moody's restrictions on copying, transmission, redistribution and storage without written consent; FRED also notes revisions. NOT ACCEPTED.
- FINRA TRACE enhanced historical: fee-based/contractual; no paid route pursued. NOT ACCEPTED.
- ICE BofA OAS: Cycle 1 licensing and current-history limitations unchanged. NOT ACCEPTED.
- Federal Reserve HQM corporate par yields: monthly, not the frozen daily/weekly OAS target; point-in-time and redistribution gates not established. NOT ACCEPTED for this design.
- ETF price/return volatility is not a corporate credit-spread target; using it would require a new candidate identity and separate novelty/source review.
- CFTC CDS feature remains NOT ACCEPTED pending full workbook schema, historical dimension continuity and immutable first-release-vintage evidence.

Both source-screen cycles are consumed. No source passed both sides; no hypothesis admission, preregistration, model or backtest. This is not a performance rejection. Re-entry requires a materially different public target with clear terms, adequate history/frequency and point-in-time availability, under a new task identity/timebox if the target question changes. No workflow, bridge, credential, permission or automation changes were made.
