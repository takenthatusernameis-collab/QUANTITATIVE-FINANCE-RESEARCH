# Pending next task — MEXC research resumption and data-frontier assessment

**Task ID:** `MEXC-RESEARCH-DATA-FRONTIER-ASSESSMENT-2026-12-10`  
**Status:** READY FOR NEXT AGENT — pending  
**Priority:** HIGH — determine the shortest evidence-based route back to substantive quantitative research  
**Difficulty:** MEDIUM  
**Timebox:** maximum 3 substantive cycles or 3 calendar days from recorded UTC start, whichever expires first  
**Mode:** research and source-feasibility assessment only; no strategy outcome calculations and no market-data acquisition

## Objective

Determine whether the factory can responsibly resume quantitative research through either:

1. a materially distinct, falsifiable hypothesis supported by data already available in the repository; or
2. one specific, materially better MEXC data source that would unlock a genuinely new research question.

This task is intended to end repetitive candidate-discovery cycles. Do not produce a candidate quota, create a strategy merely to keep the queue active, or substitute engineering/documentation work for quantitative research. The correct result may be **NO-GO — KEEP THE RESEARCH QUEUE PAUSED**.

## Starting evidence and constraints

1. Reconcile exact `main` HEAD, the README, active issues, the research task inventory and completed experiment reports before beginning.
2. The current pinned 256-contract dataset is a **current-catalogue survivor cohort**, not a complete or historically representative MEXC universe. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
3. The compact pinned inputs previously used for exploratory studies are:
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
   - Common candle calendar: 731 daily bars from 2024-12-07 through 2026-12-07 UTC.
4. Do not open, summarize, derive features or targets from, or otherwise use protected candle indices 584–730 for any candidate outcome or selection.
5. The research scope remains MEXC-listed instruments across all applicable asset categories. Do not impose a crypto-only, familiar-assets-only or USDT-only universe by convenience. Keep product mechanics distinct; do not mix spot and perpetual products without an explicit, economically coherent design.
6. Existing work that must not be tuned, reversed, subsetted or reopened includes: pair/relative-value screens, cross-sectional momentum, one-day reversal, Daily MAX, BAB/low-risk, low-volatility premium, Amihud/liquidity premium, salience, CLV/close-location pressure, volatility compression, cohort breadth, cross-sectional dispersion, downside-shock/forward-volatility, leave-one-out peer-volatility forecasting, Garman–Klass/OHLC range-variance forecasting, and price-pressure-to-future-funding. Reconcile any newer or additional closures found on `main`; this list is not permission to ignore later work.
7. Prior funding research exposed two specific limitations: the archive omits `collectCycle`, so missing/variable settlement gaps cannot be classified reliably, and settlement timestamps do not establish when rates became observable. Do not use funding as a predictive feature without defensible point-in-time availability evidence.

## Workstream A — audit the data frontier

Review current **official MEXC documentation** and primary/reputable research literature. Assess no more than four materially different data families:

- **Point-in-time instrument lifecycle and universe history:** dated catalogue membership, listing/delisting events, contract changes and category/product identity for all applicable MEXC categories.
- **Positioning and forced-flow data:** historical open interest, changes in open interest, long/short positioning where exchange-defined, and liquidation events.
- **Order-flow and liquidity data:** aggressor-side trades, trade direction/size, order-book depth and imbalance, with historical retention and timestamp availability.
- **Funding mechanics and availability:** funding-rate publication/announcement timestamps, settlement-cycle metadata such as `collectCycle`, historical schedule changes and complete event coverage.

For each family, establish from authoritative source material rather than assumptions:

1. Exact official endpoint or source and current documented response fields.
2. Whether historical data can actually be retrieved, its documented/observed lookback, pagination and retention limits, and whether access is uniform across relevant product categories.
3. Timestamp semantics: exchange event time, publication/availability time, collection/receipt time and settlement time must not be conflated.
4. Whether the exact history needed for a point-in-time backtest exists, or whether the source is only a current snapshot/live stream.
5. Data completeness, identity and lifecycle risks; practical acquisition/storage burden; and whether a source can be used without changing the existing scheduled automation.
6. At least one genuinely new economic mechanism the data could identify, with a precise predictor, target and horizon.

Mark undocumented or unverifiable fields `NOT_ESTABLISHED`. Merely showing that an endpoint exists is not evidence that usable historical observations exist. Do not claim that a current live endpoint supplies historical backfill unless documentation or archived responses prove it.

## Workstream B — determine whether existing data already supports a new test

Review all recent candidate-discovery decisions and experiment closures, including work completed after the earlier post-dispersion discovery. Compare at most two candidate mechanisms that are materially distinct from the full completed-work inventory.

For each candidate, state:

- economic mechanism and falsifiable directional prediction;
- exact predictor, target and holding/forecast horizon;
- instrument/product scope and category coverage;
- required fields and whether each is already present and validated;
- information cutoff and availability timestamp for every feature;
- sample size, missingness and point-in-time universe limitations;
- primary baseline, confounders and minimum useful effect;
- rejection/inconclusive conditions and expected information gain;
- closest published work and the precise incremental question this would test.

A changed lookback, rank, threshold, portfolio width, weighting scheme, estimator or cost assumption is not a new mechanism. A candidate requiring unavailable data is a data-frontier idea, not an admitted backtest.

## Decision rule

Return exactly one disposition:

### `EXISTING_DATA_CANDIDATE_ADMITTED`
Use only if one candidate is genuinely distinct, falsifiable and fully supportable by existing validated data with defensible point-in-time timing. Prepare **one** separate frozen quantitative task. Do not calculate its outcomes in this assessment.

### `DATA_UPGRADE_ADMITTED`
Use only if a specific new data family is demonstrably obtainable from official MEXC sources with sufficient historical depth and timestamps to test one specific new mechanism. Prepare **one** bounded data-acquisition specification for a subsequent agent. It must state endpoints, fields, pagination, asset/product coverage, time range, collection cadence, provenance, hashes, integrity/coverage checks and a minimal test dataset. Do not perform the acquisition, create a workflow or change a schedule in this task.

### `NO_GO_KEEP_QUEUE_PAUSED`
Use if no candidate or data upgrade passes. State exactly what evidence is missing, what new data would change the decision, and the objective acceptance condition that would trigger resumption. Do not create a speculative successor task or fill the queue with another generic discovery assignment.

## Deliverables

- A concise, evidence-linked decision report under `research/experiments/20261210-research-data-frontier-assessment/DECISION.md`.
- One table comparing the assessed data families and, where applicable, candidate hypotheses.
- Exact source references, endpoint names, field/timestamp definitions and access/retention evidence.
- One successor task only if one of the first two dispositions is justified.
- Update the README's pending-task pointer and close this assessment issue with the exact main commit and disposition.

Do not create a new code framework, reusable skill, test suite, dashboard or workflow as a deliverable. Use existing repository conventions and keep the result small enough to inspect.

## Hard boundaries

No candidate performance calculations, model fitting, parameter searches, final-147-bar access, new MEXC market-data requests, alternate-venue market data, future-data capture, paper/mock trading, live orders, capital deployment, credentials in files/logs, new Actions workflows, workflow edits/dispatches, cron/schedule changes, wake-up app/prompt changes or external automation changes.

This is a research/source feasibility assessment only. It does not change the existing scheduled automation.