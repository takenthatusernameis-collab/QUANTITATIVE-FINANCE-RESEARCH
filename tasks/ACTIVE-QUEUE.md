# Active Queue

Last updated: 2026-12-02

## Active

| Task | Status | Timebox / next action |
|---|---|---|
| H.8 C&I share / Bank of Canada broad USD FX source preflight (`H8-CREDIT-COMPOSITION-BOC-FX-SOURCE-PREFLIGHT-2026-12-02`) | OPEN — CYCLE 1 COMPLETE / CYCLE 2 PENDING | LOW; started 2026-12-02T06:05:19Z; maximum 2 substantive cycles; implementation deadline 2026-12-03T06:05:19Z; final conclusion deadline 2026-12-04T06:05:19Z. Implement deterministic source parsers/tests and a fixed exact-SHA workflow for ALFRED TOTCI/TOTLL plus Bank of Canada `FX_RATES_DAILY`; add the owner-comment bridge command only after tests pass, then execute once. No model/backtest. |

No research hypothesis is admitted by this source-only task.

## Recently closed

| Task | Final disposition | Evidence |
|---|---|---|
| CFTC Weekly Swaps post-2018 FX ticket-panel feature source | PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED; 2/2 cycles | [Run #46794998178](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794998178); [manifest](../reports/generated/cftc-weekly-swaps-source-preflight/46794998178/preflight.json). Full first-appearance and revision chronology remain unverified. |
| Federal Reserve H.10 FX target-panel source preflight | PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED; 2/2 cycles | [Full archive run #46805748006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46805748006); [manifest](../reports/generated/fed-h10-fx-target-panel-source-preflight/46805748006/preflight.json). Coverage complete, but 2019-02-11 first-vintage correction remains unresolved and 2020-11-27 all-ND observation is unexplained. |
| OFR collateral-wedge variation / ECB USD FX target source preflight | INCONCLUSIVE/INFEASIBLE after 2/2 cycles; candidate remains IDEA — NOT ADMITTED; no ECB request was executed | [Run #46815313608](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46815313608) and [manifest](../reports/generated/ofr-ecb-usd-fx-source-preflight/46815313608/preflight.json); [run #46815553738](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46815553738) and [manifest](../reports/generated/ofr-ecb-usd-fx-source-preflight/46815553738/preflight.json); [session report](../reports/sessions/2026-12-02/2026-12-02T051406Z_session-ofr-ecb-usd-fx-source-screen-disposition.md). |

## Queue invariants

- One canonical active task pointer; no duplicate dispatch.
- Preserve completed evidence and historical run artifacts.
- A completed source screen is not source acceptance.
- Never relax frozen acceptance gates after observing results.
- Replace a failed route with a materially different implementation in the same session when authorized; do not repeat an unchanged route after two identical non-transient failures.
- If deterministic scheduling or dispatch is unreliable, the first available agent performs the authorized next task directly, after confirming no concurrent owner.
- No model/backtest until feature and target sources are separately accepted and the hypothesis is preregistered.
