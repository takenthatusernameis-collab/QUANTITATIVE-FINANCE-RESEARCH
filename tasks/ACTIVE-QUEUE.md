# Active Queue

Last updated: 2026-12-02

## Active

- **Cboe implied-correlation term-structure source preflight** — candidate `QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01`; LOW source-only task; cycle 2 in progress; candidate remains IDEA — NOT ADMITTED.
  - Frozen: 2026-12-02T12:58:01Z; maximum 2 substantive cycles.
  - Implementation deadline: 2026-12-03T12:58:01Z.
  - Final conclusion deadline: 2026-12-04T12:58:01Z.
  - Cycle 1 [run #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778): Cboe retrieval completed; 1,177/1,174 live observations, 99.237% aligned, 1,128 common target dates; French target 49 columns and 100% complete at the 45-industry minimum. Initial parser counted 4/7 invalid rows over full history without classifying dates.
  - Cycle 2: parser now separates pre-live, live and unclassified invalid rows and live duplicates. Exact-SHA revalidation pending.
  - Overall source acceptance remains NOT_ACCEPTED due first-publication/revision and licensing uncertainty, current-vintage target and cross-universe mismatch. No model or backtest.
  - Exact-SHA runner task: [source task](CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-SOURCE-PREFLIGHT.md).

## Recently closed

| Task | Final disposition | Evidence |
|---|---|---|
| H.8 C&I share / Bank of Canada broad USD FX source preflight | CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 cycles; candidate remains IDEA — NOT ADMITTED; both sources NOT_ACCEPTED | [Final run #46832056940](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46832056940); [manifest](../reports/generated/h8-credit-boc-fx-source-preflight/46832056940/preflight.json); [closure record](../research/CLOSED-QFR-2026-12-02-H8-CREDIT-COMPOSITION-BOC-USD-FX-RV-01.md). |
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
