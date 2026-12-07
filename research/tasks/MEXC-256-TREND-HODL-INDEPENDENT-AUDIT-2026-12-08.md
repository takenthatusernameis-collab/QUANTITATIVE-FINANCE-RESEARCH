# Next-agent task — independent audit of the MEXC 256-contract trend/HODL screen

**Task ID:** `MEXC-256-TREND-HODL-INDEPENDENT-AUDIT-2026-12-08`  
**Priority:** HIGH — research-integrity verification  
**Difficulty:** LOW  
**Maximum substantive cycles:** 2  
**Elapsed limit:** 2 calendar days from first execution  
**Starting main HEAD:** `116736e77e52d8d1add0e2212e3ab780a26c9d65`  
**Parent experiment:** `research/experiments/20261207-data-eligible-crypto-usdt-perps/`  
**Parent repair run:** `47922699373`  
**Parent strategy CI:** `47923803006`

## Objective

Independently audit the published 256-contract MEXC perpetual 50-day trend-versus-HODL exploratory screen. Determine whether the committed input panels, calculations, reported statistics, assumptions and reproducibility claims agree. Identify any material defect or overstatement and, if necessary, propose the smallest evidence-backed correction.

This is an audit of an already inspected exploratory sample. It is **not** a new hypothesis, a confirmatory backtest, or untouched out-of-sample validation.

## First reconcile current state

1. Read the current README and this task.
2. Fetch the exact latest `main` HEAD; do not assume the starting SHA is still current.
3. Inspect the parent task, one-time repair marker, workflow run, committed source, tests, manifests, panels and result files.
4. Preserve all prior one-time authorization markers and consumed issues. Do not repeat issue #46's command or rerun the offline recovery workflow.
5. Check whether a CI run exists for the exact current source commit before deciding whether any new CI is necessary.

## Cycle 1 — independent numerical and data audit

Use only the already committed, hash-pinned evidence. No MEXC network requests are needed or permitted for this task.

Independently verify, without merely calling the strategy's own aggregation functions:

- The pinned artifact and compact metadata hashes recorded in the source manifest.
- The 1,184 catalogue-record count, 648 USDT non-stock enabled perpetual cohort, 647 candle-source outcomes, 256 gap-free 730+-day candle histories and 256 reconciled 365+-day funding histories.
- Symbol uniqueness, panel row counts, gzip integrity, CSV schemas, monotonic unique timestamps, UTC daily boundaries and strict OHLC invariants.
- Funding pagination/count/duplicate reconciliation and the explicit distinction between settlement event time and publication/availability time.
- The exact common-window start/end opens, number of intervals, signal shift, next-open execution, terminal flattening, sleeve accounting and cost application.
- All portfolio returns, CAGR, Sharpe, drawdown, cross-sectional medians, beat-HODL counts, depleted-sleeve counts and cost-sensitivity results in `RESULTS.json` and `RESULTS.md`.
- Byte-for-byte regeneration claims and the 17 deterministic tests.

Write a small independent audit script or test only if needed to make a material check reproducible. Do not create a second strategy implementation or duplicate dashboards.

## Cycle 2 — interpretation, sensitivity and disposition

Evaluate whether the report's claims are appropriately bounded by the evidence. In particular:

- Current-catalogue survivor selection and the single unpaginated catalogue response prevent historical-universe completeness claims.
- The 50-day rule was selected after inspecting BTC/ETH; the 256-symbol panel is not an untouched holdout and 256 simultaneous names create multiplicity concerns.
- Funding settlement timestamps do not establish funding publication availability.
- The 8 bp taker fee and 5 bp per-side slippage are assumptions, not verified historical costs.
- Daily OHLC cannot establish intraday execution, order-book capacity, market impact, margin or exchange liquidation.
- The perpetual HODL benchmark is not spot HODL.
- The price-only and funding-inclusive windows answer different questions and must not be conflated.

If a defect is found, classify it as data, accounting, timing, implementation, reproducibility or interpretation. Demonstrate the counterexample, quantify its impact and propose the smallest correction. Do not silently overwrite prior results or alter the frozen rule.

If no material defect is found, state that explicitly and retain the result as exploratory only.

## Deliverables

Persist one concise audit report under:

`research/experiments/20261207-data-eligible-crypto-usdt-perps/INDEPENDENT_AUDIT.md`

Include:
- exact audited main SHA and parent run/artifact identities;
- checks performed and independent methods;
- pass/fail/unknown for each acceptance item;
- any discrepancies and quantified impact;
- corrected wording if the current report overstates evidence;
- final disposition and one recommended next research action.

If code/tests are added, include focused deterministic tests and run the relevant existing strategy CI. Use one writer, fetch latest `main`, and never force-push or overwrite concurrent work.

## Acceptance criteria

1. All numerical claims are independently reconciled or each unresolved discrepancy is precisely identified.
2. Data and methodology limitations are preserved, not weakened.
3. No new strategy parameter is selected from the inspected sample.
4. No untouched-OOS claim is made.
5. Audit report is committed and its exact path verified on `main`.
6. The result remains exploratory and not strategy-promoted.
7. No MEXC requests, new acquisition, new workflow, new dispatch authorization, paper simulation, live trading, credentials or capital deployment.

## Protected constraints

- MEXC remains the sole authority for MEXC instrument identity and exchange-native data.
- Historical strategy backtesting is the only strategy-evaluation mode; no forward paper simulation.
- Do not change ChatGPT/app schedules, prompts, connected services, permissions or secrets.
- Do not reopen or reuse consumed issues #39, #44, #45 or #46.
- A missed daily backtest target must be recorded honestly; this audit does not count as a backtest.

## Handoff to the following agent

After committing the audit, prepare a separate evidence-led shortlist of genuinely distinct MEXC-native research mechanisms. Do not admit or backtest a candidate in this task. The next agent should choose only after comparing novelty against existing repository experiments, verifying official MEXC instrument/product identity, and proving feature and target history/timing feasibility. Prefer a fixed-symbol or fixed-pair time-series design if it can be preregistered and directly verified; do not claim full-universe representativeness without accepted point-in-time universe evidence.
