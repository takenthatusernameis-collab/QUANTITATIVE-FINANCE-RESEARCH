# Active Queue

Last updated: 2026-12-02

## Active

| Task | Priority | Status | Timebox |
|---|---|---|---|
| [OFR collateral-wedge variation / ECB USD FX target source preflight](OFR-COLLATERAL-WEDGE-ECB-USD-FX-SOURCE-PREFLIGHT.md) | Medium | Pending source-only screen | LOW; 2 substantive cycles / 2 calendar days; started 2026-12-02T04:41:12Z; implementation deadline 2026-12-03T04:41:12Z; final conclusion deadline 2026-12-04T04:41:12Z |

**Candidate hypothesis:** `QFR-2026-12-02-OFR-WEDGE-VARIATION-ECB-USD-FX-RV-01`. It is not admitted. No model or backtest until the ECB source screen is complete and a separate preregistration is committed.

**Next action:** execute `/qfr-preflight-ofr-ecb-usd-fx-source` through the authorized control PR bridge. Inspect current and includeHistory responses, validity timestamps, publication-time alignment, currency breadth, and fully future-only target windows. If the source is only provisionally accepted, record the vintage limitation explicitly before deciding whether to preregister.

Do not reopen the closed CFTC Weekly Swaps / H.10 candidate. This task uses a different feature source (pinned OFR repo rates), a different signal construction (wedge variation rather than CFTC ticket intensity), and a different target architecture (ECB all-currency reference-rate panel rather than H.10). The prior source tasks remain closed.

The 2026-12-02 daily real-data backtest minimum was already satisfied by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); no duplicate backtest is needed.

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
