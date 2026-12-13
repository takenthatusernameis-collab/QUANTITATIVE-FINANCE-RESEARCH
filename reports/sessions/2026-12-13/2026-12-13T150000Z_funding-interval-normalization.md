# Session report — 2026-12-13 15:00 UTC — funding interval normalization

## Handoff and execution

- Previous assignment: issue [#121](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/121), successor task after taker-fee calibration.
- Handoff planned start was 2026-12-14T13:00:00Z; actual user-triggered execution began 2026-12-13T15:00:00Z and is recorded separately in the pre-outcome freeze. The hard deadline remains 2026-12-19T13:00:00Z.
- The requested ten-minute idle delay was not performed. The useful work was performed in this session instead.
- No current schedule, cron, automation prompt or Actions workflow was changed or dispatched.

## Candidate screen

| Candidate | Plausibility | Distinctness | Point-in-time validity | Breadth | Chronological feasibility | Materiality | Total / 12 | Disposition |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Actual inter-settlement duration → absolute per-event funding-rate magnitude | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Selected; descriptive measurement |
| Lagged funding sign/persistence → next event | 1 | 0 | 1 | 2 | 2 | 1 | 7 | Excluded as overlap with funding sign-reversal/transition tests |
| Funding interval irregularity → next daily return shock | 1 | 1 | 0 | 2 | 1 | 1 | 6 | Not selected; funding publication time unknown and mechanism overlaps prior gap/event-response tests |

The freeze was committed before outcome inspection at commit `360555cfab3c0a8c2de53123a41c7b69076668e6`.

## Data integrity and design

- Pinned source: MEXC run 48133793141 / artifact 16212166674; archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Exact cross-margin cohort: 1,167 of 1,180. All 1,167 candle and 1,167 funding member hashes matched coverage.csv. All categories, quote/settlement denominations and ragged cohort membership were preserved.
- Funding rows: 1,808,234; 1,801,193 admitted consecutive 1/4/8-hour intervals (2-minute tolerance); 5,874 irregular consecutive gaps; zero invalid rate rows, zero duplicate timestamps and zero backwards timestamps.
- Model sample: 1,164 interval-ready symbols, 540 UTC dates (2025-06-17 through 2026-12-08), 362,960 symbol-date cells and 1,801,193 event-count weights.
- Pre-outcome FE rank 1,703; augmented rank 1,704; weighted within-FE variance of x 0.07619. There are repeated events within symbols, common-date effects and serial dependence. No source event is treated as an independent sampling unit.

## Empirical outcome

**TEST_COMPLETED_REJECT.** The frozen feature is log(elapsed interval hours / 4); the outcome is log(1 + 10,000 × absolute funding rate). Symbol-date means are weighted by event count, with symbol and UTC-date fixed effects and two-way symbol/date cluster inference.

- Full sample: coefficient −0.240899; SE 0.042254; 95% CI [−0.323902, −0.157896]; p = 1.96×10⁻⁸; within partial R² 0.01942.
- Chronological train before 2026-04-01: coefficient −0.093058; 95% CI [−0.183460, −0.002656].
- Chronological holdout from 2026-04-01: coefficient −0.565502; 95% CI [−0.695420, −0.435583].
- Linearized whole-market 7-day date-score block sensitivity (5,000 draws): 95% interval [−0.322161, −0.148529]. It is explicitly not a full refit bootstrap.
- Leave-one-symbol-out estimates among the eight largest absolute symbol score contributors remain negative (−0.243831 to −0.240840), with intervals below zero.
- Independent pandas/groupby reproduction passed: same event counts, cohort, symbol-date cells, coefficients, confidence intervals, within R² and variance to floating-point precision.

The positive accumulation prediction was rejected. This is a descriptive event-measurement association only. Funding settlement time does not establish publication/availability time; this cannot be described as a historical real-time predictor, causal relation, carry strategy or trading alpha.

## State and next step

- Source acceptance: NOT_ESTABLISHED.
- Historical-universe acceptance: NOT_ESTABLISHED.
- No validated/promotable trading alpha established.
- The protected separate 256-panel indices 584–730 were not accessed.
- No new market-data requests, workflow changes/dispatches, future capture, trading, credentials, schedules/cron or external automation changes occurred.
- Repository consistency validation: equivalent checks against live GitHub contents passed for registry row/disposition counts, machine-board latest pointers, successor issue/task references, strategy-alpha status and source/universe acceptance. The repository's Python validator was updated for this state but was **not executed in a local checkout** in this session; the container could not resolve GitHub to obtain a checkout. The next agent should run `python research/validate_research_state.py` from its checkout before further work.
- Successor task: [research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-FUNDING-INTERVAL-NORMALIZATION-REJECT-2026-12-13.md](../../../research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-FUNDING-INTERVAL-NORMALIZATION-REJECT-2026-12-13.md); tracking issue: [#122](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/122).
