# Active source and research task queue

Last updated: 2026-12-02T00:20:00Z



## Active

| Task | Status | Timebox / next action |
|---|---|---|
| [CFTC TFF top-four concentration / VIX source preflight](CFTC-TFF-CONCENTRATION-VIX-SOURCE-PREFLIGHT.md) | ACTIVE — source feasibility only; no hypothesis admitted | LOW; 2 cycles; implementation deadline 2026-12-02T23:49:35Z; final conclusion deadline 2026-12-03T23:49:35Z. Cycle 1 #46775975366 found an API field alias defect. Cycle 2 run #46776373890 exposed an overly broad commodity-code dedup rule and a one-return target-window overcount; both are corrected. Final exact-SHA rerun and source disposition remain. |

## Recently closed

| Task | Status | Evidence |
|---|---|---|
| [CFTC Cleared Margin Reports source preflight](CFTC-CLEARED-MARGIN-SOURCE-PREFLIGHT.md) | CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 cycles; source NOT_ACCEPTED; no performance conclusion | [Exact-SHA run #46744664725](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744664725); [final manifest](../reports/generated/cftc-cleared-margin-source-preflight/46744664725/preflight.json); [final session report](../reports/sessions/2026-12-01/2026-12-01T210405Z_session-cftc-cleared-margin-final-disposition.md); [post-closure CI #46745438119](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46745438119) |
| Restore deterministic research action selector and regression suite | COMPLETED — restored from the verified historical implementation; 19 selector tests included in the repository admission-guard suite | [commit](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/0cc998e503a776a8a0a8e4f5237dd3092a30cbea); [CI run #46647197050](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46647197050); [session report](../reports/sessions/2026-12-01/2026-12-01T123333Z_session-decision-hierarchy-restoration.md) |
| [EIA DHHNGSP ALFRED initial-release target-vintage preflight](EIA-DHHNGSP-ALFRED-TARGET-VINTAGE-PREFLIGHT.md) | CLOSED — INCONCLUSIVE/INFEASIBLE for this exact route; frozen target-panel completeness gate failed | [Final manifest](../reports/generated/eia-ngs-regional-storage-source-preflight/46593778196/preflight.json); [exact-SHA run #46593778196](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46593778196); [session report](../reports/sessions/2026-12-01/2026-12-01T070045Z_session-eia-alfred-target-vintage-disposition.md) |
| [EIA regional-flow / NYMEX futures-volatility](EIA-NGS-REGIONAL-FLOW-NYMEX-FUTURES-VOLATILITY.md) | CLOSED — REJECTED under frozen forecasting criteria; event-time alignment defect also recorded | [Result #46604562016](../reports/generated/eia-regional-flow-futures-volatility/46604562016/result.json); [closure record](../research/CLOSED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md); [session report](../reports/sessions/2026-12-01/2026-12-01T081930Z_session-eia-regional-flow-futures-volatility-disposition.md) |
| [DOL state-IUR first-release archive preflight](DOL-STATE-IUR-ARCHIVE-PREFLIGHT.md) | CLOSED — INCONCLUSIVE/INFEASIBLE after two cycles; 588/589 PDFs parsed, one 403, 54 missing IUR values and target NOT ACCEPTED | [Exact-SHA run #46702110691](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46702110691); [metadata artifact 15516093007](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46702110691); [final report](../reports/sessions/2026-12-01/2026-12-01T172547Z_session-dol-state-iur-recovery-and-target-screen.md) |
| Retire closed DOL state-IUR dispatch route | COMPLETED — removed the stale PR #15 command and deleted the manually dispatchable workflow; retained source code and evidence for audit; final admission guard passed 347 tests (5 skipped) | [session report](../reports/sessions/2026-12-01/2026-12-01T181852Z_session-retire-closed-dol-dispatch-route.md); [CI #46714323134](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46714323134) |

A closed source-feasibility result is not a performance rejection. A rejected forecasting specification is not a strategy ranking. Preserve all evidence; do not silently reopen, extend, retune or repeat an unchanged route. Any materially changed target or information set requires a new hypothesis identity, preregistration and timebox, and must not reuse inspected confirmation data.
