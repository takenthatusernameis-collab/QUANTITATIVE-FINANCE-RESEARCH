# Next-agent task — fresh MEXC research candidate discovery

**Task ID:** MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-08  
**Status:** completed — one candidate admitted; no outcome analysis performed

## Completion record — 2026-12-08

The candidate comparison and decision are recorded in [DECISION.md](../experiments/20261208-funding-carry-candidate-discovery/DECISION.md). One candidate passed feasibility and duplication review: a fixed daily MAX cross-sectional long/short replication. The next agent task is [MEXC-DAILY-MAX-LS-2026-12-08.md](MEXC-DAILY-MAX-LS-2026-12-08.md).

Funding-ranked prediction was not admitted because funding publication/availability time is absent; the pinned dataset supports funding only as realized post-settlement P&L attribution. Perpetual-basis prediction was not admitted because synchronized MEXC spot/index/mark basis data are absent. No strategy outcome was calculated in this discovery task.
  
**Difficulty:** MEDIUM  
**Timebox:** 2 substantive cycles; 3 calendar days maximum  
**Mode:** literature and existing-data feasibility first; research-only  
**Live trading, paper trading and capital deployment:** prohibited

## Objective

Select one materially distinct, falsifiable next research question for the MEXC-only research factory. Compare a shortlist of no more than three mechanisms and admit at most one candidate into a new frozen experiment task. Optimize for evidence quality and useful learning, not activity or implementation volume.

## First actions

1. Read the current README, institutional long/short policy and main HEAD. Reconcile all open, ready, completed and awaiting-data tasks before proposing candidates. Main is the sole source of truth.
2. Avoid duplication of tasks already ready, running, completed or awaiting data. Do not reopen the rejected 50-day momentum, one-day reversal or all-pairs studies.
3. Initially inspect only existing pinned MEXC research data, reports and source. No new MEXC requests, Actions workflows, dispatch bridges, scheduler changes or future-data capture are part of this discovery task.

## Candidate comparison

For up to three genuinely distinct mechanisms, state:
- economic mechanism and falsifiable directional/predictive hypothesis;
- MEXC product and exact available source fields required;
- instrument/cohort eligibility and whether the claim is fixed-survivor-cohort or full point-in-time universe;
- feature/target timing, baseline, smallest useful historical test and sample sufficiency;
- proportionate chronological validation design;
- fees, funding, turnover and execution frictions that can be supported or defensibly bounded;
- key confounders, failure modes and advance/reject/inconclusive criterion;
- what new information it adds beyond existing completed and queued work.

Prefer a different mechanism over another lookback, threshold, sort-width or cost variation of a rejected idea. Do not pad the shortlist with cosmetic variants.

## Institutional long/short preference

When candidates are otherwise comparable, give a modest soft preference to systematic long/short or market-/factor-neutral research. Consider explicit legs, factor/risk exposures, gross/net exposure, concentration, funding/cost attribution and short-side feasibility. This is only a tie-breaker: stronger evidence, cleaner identification, better MEXC data feasibility or more useful learning wins. Do not invent a short leg or imply equal-dollar long/short is beta-neutral.

Current data are predominantly daily OHLC and settled funding. They do not automatically establish historical spread, depth, borrow, fills, liquidation paths, fundamentals or point-in-time beta/factor inputs. Reject or narrow candidates whose essential inputs cannot be measured or defensibly bounded.

## Evidence and universe constraints

- MEXC alone defines native instrument identity, product type, universe membership and exchange-native prices/funding.
- Cross-sectional or general-universe conclusions require an accepted point-in-time eligible MEXC universe. Source and historical-universe acceptance remain NOT_ESTABLISHED; any study on the existing 256-contract current-catalogue survivor cohort must be explicitly restricted to that cohort and disclose survivorship.
- No arbitrary top-N, volume, price, market-cap, familiarity or convenience filters.
- Freeze hypothesis, sample, feature/target definitions, timing, baseline, costs, metrics, exclusions and validation before inspecting the outcomes used to judge it.
- Reuse verified data where fit-for-purpose. Missing inputs do not permit another venue or silent hypothesis substitution.
- Distinguish predictive association from an executable net strategy. Do not claim execution capacity without spread/depth/market-impact evidence.

## Deliverables

1. A short decision report comparing at most three candidates, with evidence sources and feasibility gaps.
2. Exactly one next-agent task file only if a candidate passes feasibility and duplication checks; freeze its hypothesis and minimum defensible evidence plan, but do not execute its outcome analysis here.
3. If no candidate is defensible, record the blocker and a clear re-entry condition rather than manufacturing a candidate.

## Boundaries

No parameter searches, no access to the excluded final momentum segment to rescue/re-rank the rejected study, no new MEXC requests, no new workflow/dispatch bridge, no app/ChatGPT schedule or external automation changes, no paper/mock trading, no live orders, no credentials or capital deployment. Preserve source-acceptance and historical-universe statuses as NOT_ESTABLISHED unless new evidence justifies changing them.
