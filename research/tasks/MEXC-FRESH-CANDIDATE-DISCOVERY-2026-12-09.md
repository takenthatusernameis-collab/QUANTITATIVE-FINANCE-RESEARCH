# Next-agent task — fresh MEXC long/short candidate discovery after daily MAX

**Task ID:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09`  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — replenish the research queue without recycling rejected or inconclusive signals  
**Difficulty:** MEDIUM — maximum 4 substantive cycles or 5 calendar days, whichever expires first  
**Mode:** literature and source feasibility first; no strategy outcome calculations unless a genuinely new candidate is separately admitted

## Starting state

- Reconcile current `main` HEAD and the complete README before work.
- Pair screen: no pair passed validation; pair data-quality audit found no basic raw-file defect explaining the MOCA hub. See `research/experiments/20261208-all-pairs-systematic-long-short/PAIR_DATA_QUALITY_AUDIT.md`.
- Daily reversal and corrected 50-day momentum are rejected for the pinned 256-contract survivor cohort.
- Daily MAX replication is closed as INCONCLUSIVE: development was negative, validation was near zero at base costs, the high-MAX long leg lost, and uncertainty was material. Do not reopen or cosmetically vary MAX.
- The 256-contract data remain a current-catalogue survivor cohort. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Objective

Produce a comparative shortlist of at least three materially distinct institutional-style long/short mechanisms that have not already been tested in this repository. Prefer mechanisms with a falsifiable economic channel, complete eligible cross-sectional coverage and data fields already available in the pinned MEXC panels. Do not force a candidate simply to meet a numeric quota: if fewer than three survive novelty and feasibility screening, explain why.

## Required work

1. Read the README, institutional long/short policy, hypothesis registry, active queue and recent experiment reports.
2. Exclude cosmetic variations of pair cointegration, 50-day momentum, daily reversal, MAX, BAB/low-risk, CLV, volatility compression, breadth, cross-sectional dispersion, downside-shock and Amihud studies.
3. For each candidate, state the mechanism, expected direction, exact signal/target, required fields, sample sufficiency, point-in-time timing, portfolio construction and realistic cost/short-side requirements.
4. Review relevant academic literature and repository prior results; identify the closest replication and explain what is genuinely different.
5. Audit data feasibility against the exact pinned MEXC source manifest and panel hashes. Do not use another venue, third-party price source or new MEXC request.
6. Treat funding `settleTime` as an event timestamp, not publication availability. Do not admit funding as a predictive feature without primary evidence of availability.
7. Rank candidates by research value, novelty, data feasibility and ability to distinguish signal from market beta. Choose at most one for admission.
8. If one candidate is admitted, create a separate concise task with frozen hypothesis, timing, sample, costs, validation and rejection criteria. Do not calculate its outcomes in this discovery task.

## Boundaries

No MEXC network requests, new acquisition, future-data capture, paper/mock trading, live trading, capital deployment, new Actions workflow, schedule change or external automation change. Do not open the final 147 bars from the existing 731-bar panel. Do not alter source files, cohort membership or prior results.

## Deliverables

- A decision report under `research/experiments/20261209-fresh-candidate-discovery/DECISION.md`.
- A concise candidate matrix with explicit rejection reasons.
- If admitted, one new frozen task under `research/tasks/` and one handoff issue.
- Update the active queue only where necessary.
- Preserve all previous negative and inconclusive results unchanged.
