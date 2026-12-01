# Session — EIA regional-flow / NYMEX futures-volatility red-team and closure

- **Session timestamp (UTC):** 2026-12-01T08:19:30Z
- **Repository head inspected:** `e6fe8c2f7f130a97e29a5dd5b45d11601bb11999`
- **Empirical source commit:** `24af6cea7745d716476cbf849b4a53bf8a893094`
- **Empirical run:** [#46604562016](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46604562016)
- **Admission-guard run for the empirical commit:** [#46604562049](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46604562049)
- **Post-closeout admission-guard run:** [#46607335399](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46607335399)
- **Closeout commit:** `c75a66a27b6dea4732cbf3f59a42ff0e99eea1bd`

## Objective and reconciliation

Followed the README wake-up contract: inspect current main, active runs, open PRs, hypothesis registry, active queue, preregistration, implementation, tests, workflow and persisted outputs. Main was `e6fe8c2`; no concurrent Actions runs were queued or in progress; PR #15 remained open and draft. The 2026-12-01 daily real-data backtest minimum was already satisfied by the distinct H.4.1 run #46545607461. The EIA regional-flow run was additional research, not quota-driven.

The empirical run used exact source commit `24af6cea7745d716476cbf849b4a53bf8a893094`. Both the forecast job and evidence-persistence job succeeded. The run produced 466 persisted forecast rows across primary and 2018-transition sensitivity variants, an exclusion ledger and a JSON result manifest. The workflow's pre-retrieval deterministic gate ran **58 tests**, all passing.

## Research output — independent reproduction

Independently parsed the committed `forecast_rows.csv` and recomputed RMSE and MAE from the stored baseline/augmented errors for all six groups. All values matched the result manifest to floating-point precision. Recomputed each row's realized variance as the sum of squares of its five persisted log returns; maximum absolute difference from the stored realized variance was **0**.

| Evaluation | N | Baseline RMSE | Augmented RMSE | RMSE improvement |
|---|---:|---:|---:|---:|
| Primary train (in-sample) | 139 | 0.716976 | 0.716964 | +0.0016% |
| Primary validation | 43 | 0.996314 | 0.998662 | -0.2357% |
| Primary test | 48 | 0.721885 | 0.723650 | -0.2446% |
| Transition sensitivity train | 142 | 0.722314 | 0.722300 | +0.0020% |
| Transition sensitivity validation | 44 | 1.069250 | 1.071865 | -0.2446% |
| Transition sensitivity test | 50 | 0.698531 | 0.700666 | -0.3057% |

Primary standardized regional-dispersion coefficient: **-0.006341**. Mean paired test squared-error reduction: **-0.002552**; 95% circular moving-block-bootstrap interval: **[-0.005151, -0.000126]**. Transition-sensitivity coefficient: **-0.006974**. Only the frozen minimum-sample criterion passed; all other five support criteria failed. The augmented predictor worsened out-of-sample RMSE in both validation and test, and the bootstrap interval is entirely below zero.

**Disposition:** `REJECTED — FROZEN FORECASTING SPECIFICATION`. This is a rejection of the preregistered forecast model, not a strategy PnL result.

## Red-team finding — temporal misalignment

The preregistration specifies a Thursday WNGSR event and uses EIA's daily NYMEX close. The official EIA WNGSR schedule states the standard release is Thursday at **10:30 a.m. ET** ([EIA schedule](https://irtest.eia.gov/ngs/schedule.html); [EIA methodology](https://ir.eia.gov/ngs/methodology.html)). EIA's natural-gas futures history states that prices are official NYMEX daily closes at **2:30 p.m. ET** ([EIA source notes](https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp)).

The implemented frozen target sets the prior Wednesday 2:30 p.m. close as its baseline and the Thursday close as the first target observation. That first close-to-close return begins approximately **20 hours before** the regional predictor is published. It therefore includes substantial pre-information time and is not a strictly post-release five-session forecast. This defect is independent of the negative empirical result and further restricts interpretation.

The correct response is not to shift the target and reuse the inspected sample. The frozen specification is closed. Any future investigation needs a new hypothesis identity/timebox, a timestamped forecast decision, a target wholly after that timestamp, independently justified target provenance and untouched confirmation observations. The existing validation/test set must not be reused for a post-hoc corrected target.

## Repository changes in this session

- Updated the hypothesis registry to `CLOSED — REJECTED` with the full empirical result and timing caveat.
- Closed the active task and removed it from the active queue.
- Added a canonical closure record.
- Retired the hypothesis-specific empirical workflow.
- Added a fail-closed check to the preserved research module; it refuses to retrieve sources or rerun once the closure record exists.
- Added regression tests for closed-hypothesis execution and workflow retirement.
- Added a general event-time/target-window alignment rule to the README.
- Updated the README's latest session pointer and disposition summary.
- Preserved the original preregistration, source artifacts, module, tests, run manifest and forecast CSVs.

## Daily KPI

**SATISFIED** for 2026-12-01 by distinct H.4.1 real-data run [#46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). The current run was additional research and was not counted as a quota-driven duplicate.

## Verification and limitations

- Empirical run #46604562016: both jobs succeeded; persisted forecast audit reported PASS.
- Empirical source-commit deterministic gate: 58 tests passed.
- Post-closeout admission-guard run #46607335399 completed successfully: `RESEARCH_ADMISSION_GUARD=PASS`; **291 repository tests passed**, including both new closed-hypothesis regression tests.
- Feature source is VERIFIED for the public original-estimate archive; target source remains PROVISIONAL because historical correction policy is not established.
- The 45-day target is synthetic and non-executable. No PnL, causal or strategy-ranking claim is made.
- No active admitted hypothesis or bounded source/engineering task remains in the queue. No concurrent run was active at reconciliation.

## Research versus operations

Approximately 70% research/red-team analysis; 30% repository reconciliation, closure and regression protection.

## Next

Do not reopen this target or retest the same inspected holdout. Explore a genuinely independent mechanism/source only after defining public information timing, target provenance and an untouched confirmation design before implementation.
