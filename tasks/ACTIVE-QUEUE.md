# Active Queue

Last updated: 2026-12-02

## Active

No source-only or admitted research task is currently active.

**Next wake-up:** conduct adaptive hypothesis discovery and source-feasibility screening for a materially different information mechanism. Select a candidate only after verifying independent source availability, publication timing, revision policy, sample depth, and a defensible novelty test. Preregister before any model or backtest.

Do not reopen the CFTC Weekly Swaps feature-source screen or the Federal Reserve H.10 target-source screen under their closed two-cycle budgets. Any alternative CFTC/FX route requires a new task identity, a materially different data architecture, and an explicit timebox. Do not backtest the joint hypothesis until both feature and target sources are independently accepted.

The 2026-12-02 daily real-data backtest minimum was already satisfied by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); no duplicate run was needed.

## Recently closed

| Task | Final disposition | Evidence |
|---|---|---|
| CFTC Weekly Swaps post-2018 FX ticket-panel feature source | PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED; 2/2 cycles | [Run #46794998178](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46794998178); [manifest](../reports/generated/cftc-weekly-swaps-source-preflight/46794998178/preflight.json). Full first-appearance and revision chronology remain unverified. |
| Federal Reserve H.10 FX target-panel source preflight | PROVISIONAL SOURCE FEASIBILITY / NOT ACCEPTED; 2/2 cycles | [Full archive run #46805748006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46805748006); [manifest](../reports/generated/fed-h10-fx-target-panel-source-preflight/46805748006/preflight.json). Coverage complete, but 2019-02-11 first-vintage correction remains unresolved and 2020-11-27 all-ND observation is unexplained. |

## Queue invariants

- One canonical active task pointer; no duplicate dispatch.
- Preserve completed evidence and historical run artifacts.
- A completed source screen is not source acceptance.
- Never relax frozen acceptance gates after observing results.
- Replace a failed route with a materially different implementation in the same session when authorized; do not repeat an unchanged route after two identical non-transient failures.
- If deterministic scheduling or dispatch is unreliable, the first available agent performs the authorized next task directly, after confirming no concurrent owner.
- No model/backtest until feature and target sources are separately accepted and the hypothesis is preregistered.
