# Pending next task — mandatory new hypothesis test and supplementary MEXC data-frontier assessment

**Task ID:** `MEXC-RESEARCH-DATA-FRONTIER-ASSESSMENT-2026-12-10`  
**Status:** READY FOR NEXT AGENT — pending  
**Priority:** HIGH — complete the mandatory research test in this session  
**Difficulty:** MEDIUM  
**Timebox:** maximum 3 substantive cycles or 3 calendar days from recorded UTC start, whichever expires first  
**Mode:** execute one new quantitative hypothesis test from existing repository data; optional source/data-frontier assessment only after the test

## Non-negotiable session requirement

**Execute at least one genuinely new, falsifiable quantitative hypothesis test using data already available in the repository in this session.** This is mandatory regardless of prior no-go decisions, an empty candidate queue, incomplete source acceptance, unresolved historical-universe acceptance, unavailable data families, or negative/inconclusive prior experiments.

Do not end the session with a candidate shortlist, literature review, feasibility audit, proposed task, pipeline change, or `NO_GO_KEEP_QUEUE_PAUSED` instead of a test. If the first candidate is blocked by unavailable fields or inadequate history, select another genuinely distinct hypothesis that can be tested with available repository inputs. The result may be negative or inconclusive; scientific honesty is mandatory, but omitting the test is not an allowed outcome.

A test counts only when the agent has actually computed and reported empirical results for a predeclared hypothesis against a credible baseline. A test plan or a code change without a measured result does not count. A data-frontier assessment may be appended after the test but never substitutes for it.

## Starting evidence and constraints

1. Reconcile exact `main` HEAD, this README, active issues, the research task inventory and completed experiment reports before beginning.
2. The current pinned 256-contract dataset is a **current-catalogue survivor cohort**, not a complete or historically representative MEXC universe. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. This limits inference; it does not block a properly caveated exploratory test on the available fixed cohort.
3. The compact pinned inputs previously used for exploratory studies are:
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
   - Common candle calendar: 731 daily bars from 2024-12-07 through 2026-12-07 UTC.
4. **Do not open, summarize, derive features or targets from, or otherwise use protected candle indices 584–730.** Restrict all inputs and target endpoints to the unprotected sample; any forward target must end no later than index 583.
5. The research scope remains MEXC-listed instruments across all applicable asset categories. Do not impose a crypto-only, familiar-assets-only or USDT-only universe by convenience. The available pinned cohort is narrower than the full research mandate; label it accurately and do not generalize it to all MEXC categories.
6. Existing work that must not be tuned, reversed, subsetted or reopened includes: pair/relative-value screens, cross-sectional momentum, one-day reversal, Daily MAX, BAB/low-risk, low-volatility premium, Amihud/liquidity premium, salience, CLV/close-location pressure, volatility compression, cohort breadth, cross-sectional dispersion, downside-shock/forward-volatility, leave-one-out peer-volatility forecasting, Garman–Klass/OHLC range-variance forecasting, and price-pressure-to-future-funding. Reconcile any newer or additional closures found on `main`; this list is not permission to ignore later work.
7. Prior funding research exposed two specific limitations: the archive omits `collectCycle`, so missing/variable settlement gaps cannot be classified reliably, and settlement timestamps do not establish when rates became observable. Do not use funding as a predictive feature without defensible point-in-time availability evidence.
8. Do not use new MEXC market-data requests as a prerequisite for the mandatory test. Use existing repository data and choose a hypothesis compatible with the fields and dates already available.

## Workstream A — select and execute one new hypothesis test (mandatory)

1. Review the completed experiment inventory and relevant research literature. Identify at most two plausible hypotheses that are materially different in economic mechanism from prior completed work. Do not generate a long candidate list or cosmetic variants.
2. Select one hypothesis that can be tested with fields already available in the repository. Prefer a simple, interpretable price/volume hypothesis when other data are blocked. The unresolved historical universe does not prevent an exploratory fixed-cohort test.
3. Before examining the outcomes used to judge it, freeze a concise evidence plan containing:
   - economic mechanism and falsifiable directional prediction;
   - predictor, target, forecast/holding horizon and exact information cutoff;
   - fixed instrument cohort and sample period, with all limitations;
   - primary baseline and benchmark;
   - one primary metric, relevant cost treatment and missing-data rules;
   - chronological evaluation and uncertainty procedure appropriate to the sample;
   - explicit advance, reject and inconclusive criteria.
4. Run the test in this session. Calculate and report the observed effect, baseline comparison, sample size, uncertainty/statistical evidence where feasible, and robustness checks that are justified without turning the task into a parameter search. Do not change the hypothesis after seeing outcomes; a materially changed mechanism is a separate future experiment.
5. Independently audit timestamp alignment, leakage, look-ahead, survivorship, data gaps, concentration, overlapping targets, multiple testing and reproducibility. If the fixed cohort limits generality, keep the conclusion exploratory and cohort-specific.
6. If the first proposed test proves infeasible, do not stop. Choose another genuinely distinct hypothesis that can be executed with existing fields. The session's test requirement is not satisfied until one empirical hypothesis test has been completed.

The test must be quantitative-finance research, not merely a software, source-quality, endpoint-existence or data-integrity check. A predictive, cross-sectional, time-series, market-structure or portfolio hypothesis is acceptable when its economic mechanism and information timing are explicit. Do not require a positive return, statistical significance or strategy admission.

## Workstream B — optional MEXC data-frontier review (only after Workstream A is complete)

This may improve subsequent sessions but is secondary and must not delay or replace the mandatory test. Review no more than four materially different data families:

- **Point-in-time instrument lifecycle and universe history:** dated catalogue membership, listing/delisting events, contract changes and category/product identity for all applicable MEXC categories.
- **Positioning and forced-flow data:** historical open interest, changes in open interest, long/short positioning where exchange-defined, and liquidation events.
- **Order-flow and liquidity data:** aggressor-side trades, trade direction/size, order-book depth and imbalance, with historical retention and timestamp availability.
- **Funding mechanics and availability:** funding-rate publication/announcement timestamps, settlement-cycle metadata such as `collectCycle`, historical schedule changes and complete event coverage.

For each family, establish from authoritative source material: exact official endpoints/fields; historical retention and pagination; all applicable product/category coverage; timestamp semantics; whether backfill exists or only current/live snapshots; source completeness and identity; practical acquisition burden; and one genuinely new mechanism it could support. Mark undocumented facts `NOT_ESTABLISHED`. Endpoint existence alone is insufficient. Do not acquire data in this task.

## Required test disposition

Return exactly one test disposition, each of which requires a completed empirical test:

- `TEST_COMPLETED_ADVANCE` — evidence justifies a specific follow-up, without claiming more than the validation supports.
- `TEST_COMPLETED_REJECT` — the frozen prediction is contradicted or fails the stated economic/empirical criteria.
- `TEST_COMPLETED_INCONCLUSIVE` — the test ran but the evidence cannot resolve the hypothesis.

**Do not use `NO_GO_KEEP_QUEUE_PAUSED`, a data-upgrade proposal, or a source limitation as a substitute disposition.** A no-go conclusion about a particular candidate is allowed only after choosing and completing another test for this session.

## Deliverables

- A concise, evidence-linked report under a new dated path such as `research/experiments/YYYYMMDD-<distinct-hypothesis>/RESULTS.md`.
- The frozen hypothesis and evidence plan, exact data hashes, sample and timing definitions, results, baseline comparison, uncertainty, costs where relevant, limitations, and test disposition.
- Minimal reproducible code/commands only if needed to reproduce the actual test; no new framework, reusable skill, test suite, dashboard or workflow.
- Optional data-frontier appendix only if Workstream A is complete.
- Update the README's pending-task pointer and close this issue only after the result is committed to `main`, quoting the exact commit and test disposition.
- If the completed test justifies follow-up work, prepare at most one focused successor task. Regardless, the next factory session remains subject to the same mandatory test floor.

## Hard boundaries

No use of protected candle indices 584–730, no new MEXC market-data requests, no alternate-venue market data, no future-data capture, no paper/mock trading, no live orders, no capital deployment, credentials in files/logs, new Actions workflows, workflow edits/dispatches, cron/schedule changes, wake-up app/prompt changes or external automation changes.

This task does not authorize or require any change to the existing scheduled automation.