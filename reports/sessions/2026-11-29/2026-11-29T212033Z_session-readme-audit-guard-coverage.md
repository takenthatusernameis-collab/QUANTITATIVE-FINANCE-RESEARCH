# Session report — README audit and admission-guard coverage

- **Session ID:** `session-readme-audit-guard-coverage`
- **Timestamp:** `2026-11-29T21:20:33Z`
- **Starting main commit:** `8ba1ca4f790067c131aef8ddca1fd197edbbedc6`
- **Objective:** Reconcile the current wake-up contract, inspect the latest research/source evidence and run inventory, then remove a demonstrated workflow-validation blind spot without launching a redundant backtest.

## RESEARCH OUTPUT

No new hypothesis was admitted and no new backtest was run. The 2026-11-29 UTC daily real-data backtest minimum was already satisfied by the distinct BGCR repo-rate dispersion forecast, [run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167). Its frozen specification was closed REJECTED; it is not being retuned or repeated.

The latest Cboe source preflight is a completed source-feasibility result, not a model or backtest. The corrected [run 46299406669](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46299406669) executed both `preflight` and `persist-evidence` jobs successfully and persisted artifact [15325326398](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46299406669/artifacts/15325326398).

### Cboe market-volume source — completed, not accepted

The corrected metadata manifest records:

- 18/18 annual CSVs retrieved for 2009–2026.
- 72,439 participant-date rows across 4,504 distinct dates, 2009-01-02 through 2026-11-27.
- All 14 expected columns in every annual file.
- Zero invalid rows, duplicate day/participant keys, cross-year rows or tape-to-total arithmetic failures.
- Corrected descriptive TRF notional share: 35.97% mean, 35.01% median, 46.17% P95.
- All-center notional HHI mean 0.1840; exchange-only notional HHI mean 0.1802.

These are descriptive source diagnostics only. The first TRF preview was superseded after the legacy D/DQ/DN codes were not initially classified; the corrected run includes the repaired taxonomy and 12 passing deterministic tests.

The annual archive's current object timestamps do not establish historical first publication: all 2009–2025 files report Last-Modified on 2026-02-28, while the 2026 file reports 2026-11-28. Cboe's official landing page describes annual files from January 2009, daily shares/notional/trade counts by market center and tape, and a UTDF/CTS basis with an accuracy caveat. Its public daily summary's 23:59 display and minute refresh during trading hours do not establish when the annual historical archive first became available or whether prior years were revised.

The source remains `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`, `hypothesis_status=NOT_ADMITTED`, `backtest_status=NOT_RUN`. The participant labels are not a stable entity map. TRF notional share is not dark-pool-only activity; HHI is concentration across reported market-center buckets, not ATS-level concentration or a complete fragmentation measure. An independently accepted target return/realized-variance series is also absent.

Official source: https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume

### Other current source dispositions

- **CFTC FCM capital source:** 295/295 monthly listing slots were found from 2002-03 through 2026-09 and eight cross-era PDF/XLSX samples were inspected. The archive still lacks exact per-report first-publication timestamps and a public historical entity-identity crosswalk. Source acceptance remains NOT_ACCEPTED; no model/backtest is authorized. See [disposition report](2026-11-29T174820Z_session-fcm-capital-source-disposition.md).
- **Treasury DTS/TGA:** the full-history audit covered 5,312 statement dates. Five PDFs lack the documented following-business-day timing note; two API/PDF detail-flow discrepancies remain outside the unchanged USD 32m tolerance. Five parser-affected dates were subsequently revalidated, but source-vintage/revision history and a complete point-in-time publication policy remain unestablished. Candidate remains unadmitted. See [triage report](2026-11-29T080427Z_session-tga-full-history-audit-triage.md) and [parser revalidation](2026-11-29T125710Z_session-tga-parser-revalidation-assessment.md).
- **Tri-party repo:** one bounded source preflight completed; source-vintage, reporting-break and target-alignment review remain required. No hypothesis was admitted.

## INFRASTRUCTURE FINDING AND CHANGE

A structural CI gap was verified in `.github/workflows/research-admission-guard.yml`. Its push and pull-request path filters watched `research/**`, `README.md` and only the guard workflow file itself. However, `research/admission_guard.py` scans every workflow under `.github/workflows/` for the exact `[QFR-ADMIT] research:` push gate and prohibits global-registry-only triggers. A change to another workflow file alone could therefore alter or remove a research gate without invoking the guard.

Fixed by:
1. Expanding both push and pull-request path filters to `.github/workflows/**`.
2. Adding a deterministic regression test that requires this coverage in both event filters.
3. Documenting the invariant in the README.

A second documentation inconsistency was found: the README's bootstrap-tree exception claimed there was no research-artifact tree, although current `main` contains `research/HYPOTHESIS-REGISTRY.md`, `reports/generated/` and `reports/sessions/`. Replaced the stale exception with a tree-state rule that explicitly recognizes the currently active research-artifact structure and only applies a reset exception if those paths are actually removed in a future deliberate reset.

## HYPOTHESES / RANKING

- `QFR-2026-11-29-BGCR-DISPERSION-EQUITY-VOL-01`: CLOSED — REJECTED under its frozen forecasting specification; no retuning.
- `QFR-CBOE-MARKET-VOLUME-SOURCE-PREFLIGHT`: source screen COMPLETED; NOT_ACCEPTED; no hypothesis admitted.
- `QFR-2026-11-29-FCM-CAPITAL-BUFFER-FUTURES-RISK-01`: IDEA — NOT ADMITTED / source acceptance NOT_ACCEPTED.
- `QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01`: IDEA — NOT ADMITTED / PARKED.

No strategy ranking or trading claim is justified by these source screens or forecast-only results.

## DAILY KPI

**MET for 2026-11-29 UTC** by [BGCR run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167). This session did not run another backtest merely to increase activity.

## REPOSITORY / ACTIONS STATE

- Starting main: `8ba1ca4f790067c131aef8ddca1fd197edbbedc6`, commit time 2026-11-29T19:13:02Z.
- GitHub Actions API reported 1,457 total runs; the latest 100 were inspected.
- Among those latest 100: 43 successful admission-guard runs, 7 failed intermediate admission-guard runs, 22 successful control-PR bridge runs, two successful Cboe preflights and one failed Cboe attempt, four successful FCM preflights and one failed FCM attempt. The failed source/guard attempts were followed by corrected runs or commits; the latest mainline guard run succeeded.
- Separate API filters for `in_progress`, `queued`, `waiting` and `requested` each returned zero runs.
- The only open PR is the intentional [control surface #15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15), still open and draft. No open standalone issues or releases were found.
- The current corrected Cboe manifest is persisted under `reports/generated/cboe-market-volume-source-preflight/46299406669/preflight.json`; raw annual CSVs were not committed.

## VERIFIED

- Current main README, registry, research modules, workflows, session reports and generated evidence tree.
- Latest main commit and Actions run inventory.
- Cboe corrected target run, both successful jobs, artifact digest and durable manifest.
- Cboe structural counts, corrected feature diagnostics and explicit non-acceptance reasons.
- BGCR daily-KPI result and rejected disposition.
- No active/queued/waiting/requested Actions runs at final pre-change reconciliation.
- Control PR #15 remains the only open draft PR and no open issues exist.

## UNVERIFIED / BLOCKED

- Cboe annual-archive first-publication timestamps and revision/vintage policy.
- Stable identity continuity for every Cboe participant bucket.
- Independently accepted target-market return/realized-variance history.
- Any predictive value, causal effect or trading edge from Cboe market-center measures.
- Exact historical CFTC FCM publication times and stable entity identity.
- Complete Treasury DTS first-release/revision history and the two unresolved API/PDF discrepancies.

## RESEARCH VS. OPERATIONS

No new empirical market-performance result was produced. The useful work was a verified correction to a CI trigger-coverage gap and a reconciliation of completed source-feasibility evidence. The corrected Cboe source screen remains unaccepted; no data-quality or scientific gate was weakened.

## NEXT

1. Keep the Cboe candidate unadmitted. Do not fit a model to the descriptive TRF/HHI preview.
2. Do not repeat the same Cboe, FCM or TGA archive pulls merely to restate known results. Reopen only on new authoritative publication/vintage or identity evidence.
3. On the next UTC research cycle, discover a materially different, source-feasible hypothesis and establish data acceptance before preregistration or implementation.
4. Use the expanded admission-guard trigger coverage to protect future workflow-only changes.
5. Preserve PR #15 open and draft; no live trading, paid data, capital deployment or strategy promotion.

## POST-COMMIT VERIFICATION

- Main change commit: [e818280](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/e818280b569935281b265ccf47a9dae555eebd2d), parent `8ba1ca4f790067c131aef8ddca1fd197edbbedc6`.
- Admission-guard push run: [46312603543](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46312603543), executed against the exact change commit `e818280b569935281b265ccf47a9dae555eebd2d`.
- `research/admission_guard.py`: `RESEARCH_ADMISSION_GUARD=PASS`.
- Deterministic suite: **129 tests executed, 125 passed, 4 skipped** because optional `openpyxl` dependencies are installed only in the task-specific Tri-Party source workflow; overall result `OK`.
- All admission-guard job steps completed successfully.
- The report-only evidence update below does not change research code, workflow gates or the admission-guard trigger scope.
