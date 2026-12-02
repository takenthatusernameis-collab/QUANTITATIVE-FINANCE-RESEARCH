# Session report — CFTC TFF concentration / VIX source screen admission

- Session UTC: 2026-12-01T23:49:35Z
- Session ID: session-cftc-tff-concentration-vix-source-screen-admission
- Objective: reconcile current QFR mainline, identify the next executable research lead, and admit a bounded source-feasibility task without prematurely admitting a hypothesis.
- Main before work: 55d79e4d294db7c7c6eb64228fd288a15db91394
- Daily KPI: 2026-12-01 UTC minimum already met by the distinct H.4.1 reserve-supply Treasury-curve-volatility backtest #46545607461. This source preflight is additional work and does not count as a new backtest.

## Verified repository state

- Active queue was empty after CFTC cleared-margin source closure.
- Main had no active workflow runs, no open issues and only the expected open draft control PR #15.
- The CFTC Weekly Swaps and CFTC Cleared Margin source routes are distinct and closed/NOT_ACCEPTED; neither was reopened.
- Research admission guard #46761275640 passed on the current main commit before this change.
- No new model is admitted by this session.

## Candidate selected

Candidate ID: QFR-2026-12-01-CFTC-TFF-TOP4-CONCENTRATION-VIX-RV-01.

Proposed mechanism: cross-market breadth of elevated top-four gross trader concentration across the official CFTC TFF futures-only contract panel. Proposed target: next-five-session realized variance of the VIX index, beyond a HAR-RV baseline.

The novelty screen found prior work on individual-market COT position shocks and volatility (Wang, 2002); cross-market risk flows between futures positioning and VIX (Cheng, Kirilenko and Xiong, 2015); and concentration measures in futures risk premia and FCM market microstructure (2023–2026). The narrower incremental question is whether breadth of top-four gross concentration across the financial-futures contract panel adds out-of-sample information about subsequent VIX volatility-of-volatility beyond VIX's own HAR-RV history. This remains a candidate distinction, not a novelty claim. A full literature review is still required.

## Source design and known limitations

- Feature: CFTC TFF Futures Only official dataset gpe5-46if, with CFTC top-four gross long/short concentration and open-interest fields.
- Target: Cboe VIX daily close history.
- Frozen history candidate: 2010-07-20 through 2024-12-31.
- Conservative signal availability: eight calendar days after the COT report/as-of date, then target observations strictly after that lag.
- Exclude known 2013, 2018–2019 and 2023 CFTC publication interruptions and isolated documented corrected report dates.
- The 2025 reporting interruption and announced 2026 semiweekly transition are outside the frozen sample.
- The CFTC archive is not a complete immutable first-release-vintage history; exact historical publication dates are not exhaustively listed. The VIX CSV has no immutable revision log.
- TFF records are contract markets, not a canonical underlying panel. Consolidated/constituent overlap and the target-linked VIX futures exclusion are handled by explicit rules.

## Work committed

- Added bounded metadata-only source-preflight module and deterministic tests.
- Added exact-SHA, read-only GitHub Actions workflow with evidence persistence only when main still equals the dispatched SHA.
- Added an exact owner-only control-PR command with cross-comment idempotency.
- Added a LOW, two-cycle source task, candidate registry row, active-queue entry and README wake-up record.
- No model, backtest, parameter search, validation/test inspection, ranking or trading activity was performed.

## Cycle accounting

Cycle 1: task design, source code, tests, workflow and dispatch contract committed. Cycle 2: pending exact-SHA runner execution, manifest reconciliation and final source disposition.

## Next action

Run the exact command /qfr-preflight-cftc-tff-concentration-vix-source on PR #15. Independently inspect the resulting manifest, including market overlap and the 8-day lag. Admit a separate preregistered hypothesis only if the source gates pass; otherwise close this exact source route INCONCLUSIVE/INFEASIBLE without a performance conclusion.


Cycle 2 note (2026-12-02 UTC): the first preflight run #46775975366 confirmed all six sampled annual TFF text-archive links and the official CFTC special-announcement page, but the API schema probe exposed an alias mismatch: the actual gross fields are conc_gross_le_4_tdr_long and conc_gross_le_4_tdr_short (without _all). This is an implementation defect, not evidence that the CFTC source is infeasible. The code now uses the observed API names and records Traders_Tot_All as a quality field; a second exact-SHA run is required before any acceptance decision.


Cycle 2 reconciliation (2026-12-02 UTC): run #46776373890 retrieved 32,931 valid CFTC rows, 755 weekly report dates and 98 contract codes. It found 4,766 repeated commodity-code/date groups, but examples show these are distinct instruments, not duplicate markets: long-term versus regular Treasury bonds, Nikkei USD versus yen denomination, and 5-year versus 10-year interest-rate swaps. CFTC_Commodity_Code is therefore not a unique underlying key. The source panel now uses CFTC_Contract_Market_Code and only removes known constituent contracts when an official consolidated contract is present. The same reconciliation caught an off-by-one in the forward target coverage check: five future returns require five future closes after the last available close, not six. Both rules are corrected before the final cycle-2 rerun.


Additional cycle-2 safeguard: the candidate feature requires a trailing 156-week 90th percentile computed only from prior observations. The source preflight now explicitly checks that each eligible market has 156 prior valid weekly concentration observations (excluding the current week), that at least 10 mature markets remain per origin, and that at least 300 post-lag VIX target windows remain after this warm-up. The five-session target check now correctly requires five future returns, ending on the fifth future trading close.
