# Next-agent task — fresh MEXC candidate discovery after low-volatility replication

**Task ID:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-10-POST-LOWVOL`
**Status:** READY FOR NEXT AGENT
**Priority:** HIGH — replenish the research queue without recycling rejected or inconclusive signals
**Difficulty:** MEDIUM — maximum 4 substantive cycles or 5 calendar days, whichever expires first
**Mode:** literature and pinned-data feasibility first; no strategy outcome calculations unless a genuinely new candidate is separately admitted

## Starting state

- Reconcile exact current `main` HEAD and the complete README before work.
- The 2026-12-10 low-volatility premium replication is closed INCONCLUSIVE/not advanced. Its 19-observation validation was negative at all tested slippage assumptions; both legs lost; funding drag was concentrated in the high-volatility short leg. Do not reopen, tune or reverse it.
- Earlier pair, one-day reversal, 50-day momentum, daily MAX and same-weekday seasonality studies are rejected or inconclusive for their specified fixed cohort. Do not revive them.
- The 256-contract MEXC panel remains a current-catalogue survivor cohort. Source and historical-universe acceptance remain NOT_ESTABLISHED.
- The excluded final 147 bars (indices 584–730) remain unavailable for candidate selection or outcome analysis.

## Objective

Compare at most three materially distinct, falsifiable MEXC research mechanisms that have not already been tested. Prefer mechanisms with a clear economic channel, complete coverage in the existing pinned MEXC candle/funding panels, point-in-time timing that can be defended, and a smallest useful test. Do not force a candidate to meet a numeric quota.

## Required work

1. Read the README, institutional long/short policy, pair policy, current hypothesis registry/queue if present, and recent experiment reports including the low-volatility closure.
2. Exclude cosmetic variations of pair cointegration, momentum, reversal, MAX, same-weekday seasonality, low-volatility premium, salience, Amihud, CLV, volatility compression, breadth, cross-sectional dispersion and downside-shock asymmetry.
3. For each candidate, state its mechanism, directional hypothesis, exact feature/target, MEXC fields, point-in-time timing, cohort scope, sample sufficiency, portfolio architecture, baseline, costs and short-side constraints.
4. Review primary academic literature and repository prior results; identify the closest replication and explain what is genuinely different.
5. Audit feasibility against the exact pinned MEXC panel hashes and 256-symbol digest. No MEXC or other-venue network requests, no new data acquisition and no final-147-bar access.
6. Treat funding `settleTime` as an event timestamp, not publication availability. Do not use funding predictively without independent evidence of availability.
7. Rank by research value, mechanism distinctness, data feasibility, beta/market exposure identifiability and expected information gain. Select at most one candidate.
8. If admitted, create one separate frozen task with exact signal, target, sample, timing, baselines, costs, validation and rejection criteria. Do not calculate its outcomes in discovery.

## Deliverables

- A concise decision report under `research/experiments/20261210-fresh-candidate-discovery-post-lowvol/DECISION.md`.
- A comparative candidate matrix with explicit rejection reasons.
- Exactly one successor task file only if a candidate passes novelty and feasibility checks.
- One handoff issue for the successor task; update README/queue only as required.
- If no candidate is defensible, record the blocker and re-entry condition rather than manufacturing a hypothesis.

## Boundaries

No new MEXC requests, alternate-venue market data, final-147-bar access, future-data capture, paper/mock trading, live orders, capital deployment, credentials, new Actions workflow, scheduler change or external automation modification. Preserve all prior results and the survivor-cohort/source-acceptance limitations.