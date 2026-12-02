# Active Queue

Last updated: 2026-12-02T15:02:48Z

## Active

No active workstreams.

## Recently closed

| Task | Final disposition | Evidence |
|---|---|---|
| SOFR volume anomaly → EFFR-SOFR basis variance forecast | CLOSED — INCONCLUSIVE under frozen criteria; 4/4 MEDIUM cycles completed early; evidence tier PROVISIONAL | Exact-SHA implementation + empirical run [#46909164953](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953); raw artifact [#15619144769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953/artifacts/15619144769); independent audit and [session report](../reports/sessions/2026-12-02/2026-12-02T150248Z_session-sofr-volume-basis-final-disposition.md); [preregistration](../research/PREREGISTERED-QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01.md). Validation/test RMSE improvements -1.0085%/-1.5969%; test paired-MSE bootstrap 95% CI [-0.080063,-0.027243]; standardized training coefficient +0.081133. Promotion fails; frozen NO-GO conjunction does not trigger. Current-vintage source caps evidence at PROVISIONAL. No retuning, PnL or strategy claim. |
| Cboe implied-correlation term-structure source preflight | CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 cycles; candidate remains IDEA — NOT ADMITTED; Cboe feature and overall source NOT_ACCEPTED; French target PROVISIONAL_ACCEPTED only as current-vintage | [Cycle 1 #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778); [cycle 2 #46890353769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46890353769); [manifest](../reports/generated/cboe-implied-correlation-term-structure-source-preflight/46890353769/preflight.json); [closure record](../research/CLOSED-QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01.md); [session report](../reports/sessions/2026-12-02/2026-12-02T132106Z_session-cboe-implied-correlation-source-closeout.md). |
| NY Fed SOFR volume / EFFR-SOFR basis source preflight | CLOSED — PROVISIONAL_ACCEPTED after 2/2 LOW cycles; 2,164 SOFR rows, 2,176 EFFR rows, 100% volume coverage, 99.4485% paired coverage, 406 non-overlapping future-only origins; maximum evidence tier PROVISIONAL due quarterly current-vintage volume revisions | [Cycle 1 #46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381); [cycle 2 #46906956934](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934); [manifest](../reports/generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json); [closure report](../reports/sessions/2026-12-02/2026-12-02T144838Z_session-nyfed-sofr-volume-basis-source-closeout.md). |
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
