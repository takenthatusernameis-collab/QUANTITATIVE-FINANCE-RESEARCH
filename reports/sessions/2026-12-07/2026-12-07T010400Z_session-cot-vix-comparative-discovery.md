# Session report — 2026-12-07 comparative discovery and COT/VIX reserve

## Objective and checkpoint

Reconcile current main, active queue, candidate inventory, recent commits and protected controls; then advance comparative discovery because no admitted hypothesis or source-screen task remains.

## Verified repository state

- Canonical wake-up contract: `README.md`; unchanged path and filename.
- Active queue: no active admitted hypothesis or source-screen task.
- Latest observed main commit before this session: `920768c2a472889d3bc1bcb249081ce22ab01d58`.
- Open pull request: PR #15, the authenticated Actions control bridge, still open and draft.
- The queue records the Z.1 mutual-fund/ETF screen closed INCONCLUSIVE/INFEASIBLE after 2/2 cycles. Do not retry its ZIP route or reopen its identity.
- BIS LBS, CFTC CDS/OAS and Z.1 routes are closed; SPF remains parked for workbook access. Treasury concepts remain parked for their recorded blockers.
- No active Actions execution was verified in this read-only checkpoint. No task-specific runner dispatch was attempted.
- The 2026-12-06 daily empirical backtest target was missed according to the canonical README. No valid backtest is available to count for this session; discovery work does not count.

## Comparative discovery: new reserve candidate

**ID:** `CAND-2026-12-07-CFTC-COT-EQUITY-POSITIONING-VIX-VOL-01`

**Mechanism:** weekly disaggregated CFTC positioning in broad U.S. equity-index futures may contain information about subsequent volatility-of-volatility in the Cboe VIX index. The testable feature family would measure category-specific net positioning and concentration relative to open interest, with a pre-specified category set and broad contract-universe rule. The target candidate is subsequent five-session realized variance of daily VIX log changes, not VIX level and not executable option P&L.

**Why materially distinct:** this uses futures positioning stocks and trader-category composition, not CDS transaction turnover, Treasury investor flows, bank claims, or survey disagreement. It is a new candidate identity and is not a revival of the closed CFTC CDS/OAS task.

### Official-source evidence

- CFTC says COT data describe each Tuesday's open interest in markets meeting its reporting thresholds. Its reports are generally released Friday at 3:30 p.m. Eastern, based on the immediately preceding Tuesday. The reports are supplied by reporting firms; trader categories are based on predominant business purpose self-reported on Form 40 and reviewed by CFTC staff. CFTC cautions that it does not know the specific reasons for traders' positions.
- CFTC states that historical data are not updated once published, which is favorable for revision integrity.
- CFTC's FAQ says a list of historical release dates is available only for the latest 13 months. This is a material point-in-time limitation for older observations; a constant Tuesday-to-Friday lag must not be assumed because holidays and exceptional delays can change actual publication dates.
- CFTC's historical viewable archive provides full reports starting in 2005; CFTC describes futures-only history back to 1986 and futures-and-options combined history back to 1995, with disaggregated/TFF history from 2006.
- Cboe's official historical-data page provides daily VIX closing values from 1990 to present. FRED's VIXCLS transcription identifies the underlying source as Cboe and daily-close frequency, but the official Cboe file should be the primary target source.
- No raw source files, hashes, API responses, release timestamp panel, COT dimension continuity audit, target revision audit or licence determination were completed in this discovery pass.

### Assessment and disposition

**RESERVE — NOT SOURCE-SCREENED; IDEA — NOT ADMITTED.** The economic question is distinct and the target has a plausible official daily history. However, the historical COT release-time gap is serious: the CFTC only exposes a 13-month historical release-date list, and a standard Friday assumption would introduce look-ahead around delayed/holiday releases. The next action is a literature/registry multiplicity review and an official-archive publication-timestamp feasibility audit. Do not promote to SCREEN NEXT until an evidence-backed, point-in-time release chronology can be established without treating the reporting date as the knowledge date. If this cannot be established, park the candidate with that blocker; do not use a fixed-lag shortcut.

## Research and operating status

- No source was accepted; no hypothesis was admitted or preregistered.
- No model, backtest, parameter search or workflow dispatch was run.
- Daily empirical-output KPI: not met by this discovery work. Record as missed unless a distinct valid real-data backtest is separately verified.
- No credentials, permissions, secrets, schedules or PR state were changed.
- Next safest action: compare this reserve against other materially different public official candidates, then select at most one for a bounded source-only task after its target and point-in-time publication path are credible.

## Sources reviewed

- CFTC COT reports and descriptions: https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm
- CFTC historical reports: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalViewable/index.htm
- CFTC release schedule: https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm
- CFTC report descriptions and historical-data FAQ: https://www.cftc.gov/MarketReports/CommitmentsofTraders/AbouttheCOTReports/index.htm
- Cboe VIX historical data: https://www.cboe.com/tradable-products/vix/vix-historical-data/
- FRED VIXCLS source/coverage cross-check: https://fred.stlouisfed.org/data/VIXCLS
