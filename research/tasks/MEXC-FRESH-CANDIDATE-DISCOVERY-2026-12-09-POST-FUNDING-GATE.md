# Successor task — fresh MEXC candidate discovery after funding-source gate closure

**Task ID:** MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-FUNDING-GATE  
**Status:** READY — discovery only; no candidate outcomes calculated  
**Difficulty:** LOW  
**Timebox:** maximum 2 substantive cycles or 2 calendar days from exact UTC start, whichever expires first  
**Mode:** offline evidence review, literature screening and source-feasibility assessment only

## Objective

Identify at most one next research candidate that is materially distinct from the completed or closed MEXC studies and can be evaluated honestly with already-pinned offline data. Compare no more than three candidates. The goal is to select a defensible question, not to manufacture a daily backtest or force an institutional long/short construction.

## Mandatory first steps

1. Reconcile current main HEAD, the root README, the institutional long/short policy, the completed pair/reversal/momentum/MAX/OHLC studies, the post-OHLC discovery decision, and the closed price-pressure/future-funding source-gate report.
2. Record exact UTC start, LOW difficulty, maximum two substantive cycles, implementation/discovery deadline and final conclusion deadline before any candidate-specific outcome calculation. This task does not authorize outcome calculation.
3. Use only existing checked-in or already downloaded pinned offline evidence. No MEXC or other-venue data requests, new artifacts, future capture or external data collection.
4. Review the current MEXC source limitations: current-catalogue survivor bias, unresolved historical listing/delisting coverage, the new 1,180-contract snapshot's undocumented catalogue exhaustiveness, and the 15 previously identified leading-history gaps.

## Frozen exclusions and non-reopening rules

Do not reopen, tune, reverse, re-window, change cohorts or create cosmetic variants of:
- all-pairs / pair-construction studies;
- one-day cross-sectional reversal;
- 50-day cross-sectional momentum;
- daily MAX / lottery-demand replication;
- Garman–Klass / OHLC range incremental-variance forecast;
- price-pressure → future funding forecast (closed at source gate because the pinned funding extract omits per-event collectCycle and complete schedule evidence).

Do not use funding as a predictor until actual publication/availability time is established. Do not infer settlement schedules from observed timestamp gaps or normalize rates by guessed cycles. Funding may be described as realized historical cash flow only where the data support that limited use.

## Candidate-screen requirements

For each of at most three candidates, document:
1. Economic mechanism and why it differs from completed work.
2. Closest literature and the precise replication/extension gap; no unsupported novelty claim.
3. Exact MEXC instrument/product scope and whether the claim is fixed-cohort, current-catalogue or historical-universe.
4. Required source fields, time alignment, sample length, missingness and information-availability timing.
5. Whether the exact fields already exist in the pinned offline data; distinguish available, absent and unverified fields.
6. A credible baseline, minimal metrics and cost/implementation constraints proportionate to the claim.
7. A clear feasibility disposition: READY, CONDITIONAL or INFEASIBLE, with explicit re-entry conditions.

The existing 256-contract panel is price-only OHLC plus funding settlement events and is a current-catalogue survivor cohort. It does not establish historical spreads, depth, trades, open interest, borrow, mark/index basis, funding publication times or liquidation paths. Do not invent proxies for unavailable data. The new 1,180-contract acquisition has raw OHLC/funding and coverage diagnostics, but source acceptance and historical-universe acceptance remain NOT_ESTABLISHED; do not silently substitute it for the pinned 256-symbol panel.

## Decision standard

- Admit at most one candidate only if it is materially distinct, literature-grounded, feasible with existing data, and its predictor fields are demonstrably available before the target period.
- Otherwise admit none and state what exact new evidence would make the strongest candidate feasible.
- Do not calculate any candidate signal-target outcomes, regressions, portfolio returns, Sharpe ratios, p-values or outcome plots during discovery.
- The daily empirical-backtest KPI is a target, not permission to skip feasibility or revive closed hypotheses. Record if no candidate is admitted and why.

## Required handoff

Commit one concise discovery decision and update the README pointer. If one candidate is admitted, prepare one new bounded successor task with a frozen mechanism, data/source gate, sample, timing, baseline, metrics, costs (where relevant), validation plan and decision criteria. Do not start that candidate in this task. If none is admitted, prepare no speculative backtest task; record the re-entry condition and close discovery.

## Protected boundaries

No MEXC/other-venue requests, new workflows, dispatch bridge, future-data capture, paper/mock trading, live orders, capital deployment, credential changes, schedule changes or external automation modifications. Do not alter the separate ChatGPT/app wake-up automation.
