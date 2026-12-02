# Session report — CFTC TFF/VIX source acceptance and new hypothesis admission

- Session timestamp (UTC): 2026-12-02T00:27:41Z
- Objective: finish the pending CFTC TFF concentration/VIX source screen, independently reconcile its final manifest, decide source acceptance and either close the route or admit a separately preregistered forecast hypothesis.
- Final main state at session start: 55da046c40bf02b0f77383e3ebdd99a1a71afe3f
- Source preflight run: [#46777107042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46777107042)
- Final source commit: d591c3b1e6c06e6f3c2770e162e8c6c5f33cd83f

## Work performed

1. Reconciled the final exact-SHA source manifest against the frozen task and earlier diagnostic runs.
2. Independently reviewed the CFTC release schedule, historical compressed archive index, TFF variable definitions and known publication interruptions.
3. Conducted a scoped scholarly search for COT trader-position/volatility studies, COT/VIX risk-flow research, concentration/microstructure research and HAR/VIX forecasting.
4. Confirmed the source preflight's maximum evidence tier is PROVISIONAL_ACCEPTED, not VERIFIED.
5. Admitted a distinct forecast-only hypothesis with a frozen four-cycle MEDIUM timebox and a preregistered HAR-RV(1,5,22) comparison.
6. Retired the completed metadata-only preflight dispatch route to prevent accidental reruns. The source code, tests and manifests remain for audit.

## Source decision

- CFTC API response: 32,931 valid rows; zero duplicate report-date/contract keys; zero missing top-four concentration values; concentration range 3.9%–100%.
- Official archive index: 17 annual text archives; sampled years 2010, 2015, 2018, 2019, 2023 and 2024 all present.
- Contract universe: 91 unique contract markets after excluding VIX-linked rows and dropping only explicitly mapped constituents when a consolidated contract is present. 755 VIX-linked rows and 2,988 constituent rows were removed; 6,084 shared commodity-code groups were audited without commodity-code deduplication.
- Mature panel: 574 report dates after 156 prior valid weekly reports and at least 10 mature markets; median 30 markets, minimum 23, maximum 44.
- Target: 3,657 valid Cboe VIX closes from 2010-07-20 through 2024-12-31; 571 complete post-lag origins and three incomplete forward windows.
- Source tier: PROVISIONAL_ACCEPTED. The eight-day lag is conservative but inferred; CFTC does not provide an exhaustive historical release-date list or immutable first-release-vintage archive, and Cboe's VIX CSV has no immutable revision log.

## Literature boundary

The scoped search surfaced:
- Wang (2002), trader-type net-position shocks and volatility in six currency futures markets.
- Cheng, Kirilenko and Xiong (2015), commodity-futures trader positions and risk flows in response to VIX shocks.
- Du, Patel and Wijesekera (2026), FCM clearing-service concentration and commodity-futures microstructure.
- Established HAR-type and market-variable VIX forecasting work.

No equivalent test surfaced for the exact proposed cross-market breadth feature as an incremental predictor of five-session VIX-index realized variance beyond HAR-RV(1,5,22). This is a narrow candidate distinction, not proof of priority or a claim that the broader mechanism is new.

## Admission

- Hypothesis: QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01
- Feature: fraction of mature contract markets where current top-four gross long or short concentration exceeds its own prior-156-valid-report 90th percentile; current report excluded from its threshold.
- Target: log mean squared daily VIX close-to-close log return over the next five sessions.
- Baseline: HAR-RV(1,5,22); augmented model adds the single concentration-breadth feature.
- Evaluation: chronological 60/20/20, one weekly observation purged at each boundary, train-only standardization/OLS, 2,000 moving-block bootstrap replications, block length four, seed 20261202.
- Support criteria: validation RMSE improvement at least 1%; test RMSE improvement at least 1%; positive lower 95% paired-loss bootstrap bound; positive standardized feature coefficient; minimum sample counts.
- Evidence tier remains PROVISIONAL. No strategy, causal or trading claim is authorized.

## Actual work versus operations

- Research work: source reconciliation and literature screen completed; one distinct hypothesis admitted and frozen.
- Operations: preflight dispatch route retired; empirical backtest workflow committed for exact-main execution.
- Empirical backtest: NOT YET EXECUTED at the time of this report.
- Daily 2026-12-02 research KPI: pending until a valid real-data backtest completes. This source screen and admission do not count as a backtest.

## Next action

Run the exact admitted commit's deterministic tests and one frozen real-data backtest. Independently recompute the persisted validation/test metrics and paired-loss bootstrap from forecast rows. Then close the task with its evidence-backed disposition; do not retune or reuse the test sample.
