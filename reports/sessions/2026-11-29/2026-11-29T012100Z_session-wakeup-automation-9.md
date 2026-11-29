# Session report — Treasury cash-flow volatility source screen

- Session ID: `session-wakeup-automation-9`
- Timestamp: `2026-11-29T01:21:00Z`
- Starting main: `036373db07febf80fe2969bf285effcb7d5325ff`
- Objective: reconcile the latest repository state, confirm the daily research KPI, screen materially different mechanisms, and select the next source-feasible research candidate without forcing a redundant backtest.

## Current repository state

- Main was at `036373db07febf80fe2969bf285effcb7d5325ff`; the recursive tree contained 50 entries and the active research-artifact tree was present.
- No GitHub Actions run was queued or running at inspection.
- PR #15 remained open and draft as the authorized control surface; no merge or PR-head execution was performed.
- No standalone open issues were present.
- The latest completed empirical hypothesis was the BGCR repo-rate dispersion forecast, closed as REJECTED under its frozen specification. Its result manifest is [run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167).
- The JOLTS labor-turnover idea remains unadmitted because a complete first-release, point-in-time industry history was not established. The Treasury auction-demand idea remains closed on source infeasibility; the term-spread industry-dispersion specification remains rejected. None was reopened or retuned.

## Daily research KPI

**MET for 2026-11-29 UTC** by the completed, preregistered BGCR real-data backtest (run 46208319167), with its rejected disposition and evidence persisted on main. This wake-up did not manufacture a second backtest or alter the frozen result.

## Research output — new candidate selected for source preflight

### QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01

**Stage: IDEA — NOT ADMITTED. No timebox has been started.**

Candidate mechanism: unusually large day-to-day changes in the Treasury General Account (TGA) balance can inject or drain reserve liquidity. The proposed predictor is the trailing five-observation root-mean-square of published daily TGA balance changes, scaled by the prior TGA balance. The proposed target is next-five-session broad equity-market realized variance, compared with a HAR-RV baseline.

This is materially different from the closed BGCR hypothesis: the proposed information is fiscal cash-flow/reserve-supply variation, not the cross-sectional dispersion of repo transaction rates. Reusing a broad-market volatility target does not make the predictor mechanism the same; however, novelty and incremental information remain unproven.

### Source evidence found

The official Treasury Fiscal Data Daily Treasury Statement page reports:
- Date range: 2005-10-03 through 2026-11-25.
- Daily release frequency; last updated 2026-11-27; next data expected 2026-11-30.
- Nine data tables.
- Operating Cash Balance table: 16,810 rows.
- Deposits and Withdrawals of Operating Cash table: 47,148 rows.
- Public API base and endpoint are documented; Treasury API documentation states that the API is open and does not require an account or registration token.

The row counts above are table-level metadata, not a verified count of unique TGA daily observations. No direct API retrieval, pagination test, row-level hash, or coverage reconciliation was performed in this source screen.

### Material data-quality and timing gates

1. **Schema transition:** Treasury's dataset notes that `close_today_bal` becomes null from 2022-04-18 following a DTS redesign. The post-change TGA closing balance is represented by the `open_today_bal` value on the distinct TGA Closing Balance account row. A parser must not silently treat the null field as zero or splice the two eras without explicit row-level validation.
2. **Account labels:** the historical account label and the later TGA label must be mapped from observed source rows, not guessed from a single current sample.
3. **Publication timing:** Treasury states that the DTS is available by 4:00 p.m. the following business day; Fiscal Data defines `record_date` as the date data was published. These semantics must be reconciled against the original dated PDF and API rows. The conservative design is to make the feature available only after the documented publication and begin the forecast on the next eligible market session.
4. **Cash-flow identity:** daily changes in the accepted TGA closing balance should be independently reconciled against Table II deposits and withdrawals, with documented rounding, timing and any non-cash adjustments. Do not assume the identity before testing it.
5. **Historical vintages:** the current dataset page does not by itself establish whether old daily values are immutable or revised. The original dated PDFs or another official vintage mechanism must be assessed before calling the history point-in-time.
6. **Coverage:** the API must be queried for the actual TGA account row. Table-level row counts are not evidence of full daily coverage, no duplicates, or a complete balance series.

### Literature and novelty screen

The screen found adjacent, economically relevant work:
- Dao, Tan and Zhou (IMF, 2025) study TGA flows and find that debt-ceiling-related flows can create large repo-spread swings and distort Treasury repo-funding supply.
- Vissing-Jørgensen (CEPR, 2026) studies TGA fluctuations and their implications for the Federal Reserve balance sheet.

These sources support the reserve-liquidity transmission mechanism; they do not establish that the proposed TGA-flow feature improves broad equity-volatility forecasts. Targeted searches did not identify this exact forecast specification, but that is not proof of novelty. The candidate remains unranked and unadmitted.

## Alternative source considered but not selected

CFTC Traders in Financial Futures data are publicly accessible and have substantial historical coverage. However, the CFTC announced on 2026-10-27 a plan to move COT publication from weekly to twice weekly by the end of 2026, with Monday data published Wednesday and Wednesday data published Friday at 3:30 p.m. ET. Historical special announcements also document material publication disruptions, including the 2023 reporting-firm cyber incident and the 2025 federal-appropriations lapse. TFF historical classifications are backcast because CFTC does not retain historical large-trader classifications. These issues make point-in-time release alignment and category interpretation a less attractive immediate next task than the daily Treasury source. No CFTC hypothesis was admitted.

## VERIFIED

- Mainline state, tree, latest commits, Actions queue, PR #15 and issue state were inspected.
- BGCR run 46208319167 completed and its evidence-backed REJECTED disposition was already persisted; the daily KPI is met.
- Treasury's official DTS page and API documentation establish a public daily dataset, date range, table inventory, API endpoints and schema notes.
- Official Treasury and peer-reviewed/working-paper literature sources were screened for the proposed mechanism.

## UNVERIFIED / BLOCKED

- Actual TGA API response rows, unique-date coverage, pagination and row-level schema.
- The exact historical account-label transition and post-2022 closing-balance representation across all rows.
- Reconciliation of Table I balance changes with Table II deposits/withdrawals.
- Exact publication timestamp versus record-date semantics for every historical observation.
- Historical revision/vintage immutability and original-PDF archive completeness.
- Predictive value, out-of-sample improvement, causal interpretation, or any trading edge.

## Changes committed

- `research/HYPOTHESIS-REGISTRY.md`: records the TGA candidate as IDEA — NOT ADMITTED with its source gates and no timebox.
- `README.md`: points to this latest session report.
- This report: records the source screen, alternative considered, limitations, and next execution.

No model code, workflow, preregistration or empirical result was created. No research gate was weakened.

## NEXT

Perform a bounded, read-only GitHub-hosted runner preflight against the exact Treasury Fiscal Data API endpoint. Fetch a small recent sample and a bounded historical sample; validate response metadata, pagination, account labels, the pre/post-2022 schema, duplicate dates and the Table I/Table II cash-flow reconciliation. Inspect original dated PDFs to establish publication timing and assess whether archived vintages can support point-in-time reconstruction. Only after these checks pass should a new timeboxed preregistration and model implementation be considered.

No live orders, capital deployment, private endpoints, paid data or credentials were used.
