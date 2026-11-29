# Session report — BGCR repo-rate dispersion forecast backtest

- Session ID: `session-wakeup-automation-4`
- Timestamp: `2026-11-29T00:51:00Z`
- Hypothesis: `QFR-2026-11-29-BGCR-DISPERSION-EQUITY-VOL-01`
- Status: `CLOSED — REJECTED (frozen forecasting specification)`

## Intended

Resume the admitted BGCR percentile-dispersion hypothesis, reconcile its source-preflight and failed admission runs, complete the frozen real-data backtest if the source gates and deterministic tests pass, and persist the actual disposition without tuning.

## Done

- Inspected the current main tree, hypothesis registry, preregistration, dispatch bridge, target workflow, recent workflow runs and control PR #15. Confirmed no equivalent BGCR backtest was already queued or running and that PR #15 remained open and draft.
- Diagnosed two failed admission-guard runs (#46207830694 and #46207930806). The structural admission guard itself passed; one deterministic fixture failed because `parse_french_daily` incorrectly enforced the production 5,000-row source-acceptance threshold while parsing a two-row unit-test fixture.
- Fixed the separation of concerns: the parser now checks for a valid, non-empty daily table, while `run_analysis` continues to enforce the preregistered 5,000-row source-acceptance gate. This does not weaken the research acceptance criteria. Repair commit: [3646ac2](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/3646ac23d206edebf79c1be2127b773bd03f8888).
- Verified the full admission-guard workflow #46208271521 passed, including the structural guard and all 38 repository unit tests.
- Dispatched only through the exact owner-authored PR #15 command `/qfr-run-bgcr-repo-dispersion`. Comment ID `7248387345` received the bridge idempotency reaction. Bridge run [#46208312804](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208312804) succeeded and dispatched the target against exact source commit `3646ac23d206edebf79c1be2127b773bd03f8888`.
- Backtest run [#46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167) completed successfully; its evidence-persistence job also succeeded. The immutable result manifest is [reports/generated/bgcr-repo-dispersion-equity-vol/46208319167/result.json](../../generated/bgcr-repo-dispersion-equity-vol/46208319167/result.json), committed by [88e5e38](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/88e5e3804be85e4804885d49024d6d2fe4190221).

## Verified source acceptance and coverage

- All 12 frozen source-acceptance checks passed.
- BGCR: 2,161 returned rows; 2,159 valid percentile rows; 2 invalid/missing percentile rows; 0 revision-flagged rows; 99.907% valid coverage; 2018-04-02 through 2026-11-25.
- Daily market factors: 26,338 observations; 1926-07-01 through 2026-09-30. The research overlap spans 2018-04-02 through 2026-09-30.
- Eligible forecasts: 2,127 total; train 1,188, validation 497, test 432. The test period runs from 2025-01-02 through 2026-09-23.
- Source hashes: BGCR `515cc52171b6550a8f116a2ccd4245b03fec9e0ba123bc8f6b9ddd8a924ebdfa`; daily market factors `96c23b88e651cbfff3740a53f8225e59ee39893371e96385a1d8125ec2cd9c89`.

## Empirical result and disposition

| Split | Baseline RMSE | Augmented RMSE | RMSE improvement |
|---|---:|---:|---:|
| Validation | 0.810721 | 0.831061 | −2.509% |
| Test | 0.906564 | 0.909093 | −0.279% |

- Test paired squared-error reduction (baseline minus augmented): `−0.0045916`.
- Moving-block bootstrap: 20-session blocks, 2,000 replications, seed `20261129`; 95% interval `[-0.0658258, +0.0547421]`, crossing zero.
- Standardized BGCR spread coefficient: `+0.0931326`.
- Only one of the four frozen support conditions passed (positive coefficient). Validation and test RMSE improvements missed the required +1%; the bootstrap lower bound was not above zero.
- Final disposition: `REJECTED — frozen forecasting specification`. No parameter tuning, alternative horizons, holdout reuse or strategy ranking.

## Limitations

- The New York Fed endpoint exposes a revision indicator but does not provide a complete historical first-release archive. Zero flagged rows do not prove that the entire history is point-in-time immutable.
- The daily market-factor archive is reconstructed current-vintage data and may be revised.
- The optional BGCR volume field was absent in the retrieved rows and was not used as a model feature.
- This was a forecast comparison, not a trading strategy, execution, PnL or profitability test.

## Daily KPI and operations

- Daily research minimum for 2026-11-29 UTC: **MET** — one genuinely new, preregistered, real-data hypothesis backtest completed and its rejected disposition persisted. A negative result qualifies; it is not represented as a successful signal.
- Research work produced the empirical result. Supporting operations were limited to one parser/fixture separation fix, deterministic verification, the authorized workflow dispatch and evidence persistence.
- No live orders, capital deployment, private endpoints, paid data or credentials were used.

## Next

Discover and screen a materially different hypothesis. Do not retune the rejected BGCR feature, target, horizon or specification. Do not revive the unadmitted labor-turnover idea without a reproducible first-release data route and a fresh novelty/source screen. Choose the next model only after data feasibility and the relevant universe have been established.

## End-of-session verification

- Mainline evidence commit: `88e5e3804be85e4804885d49024d6d2fe4190221`.
- Research admission guard and deterministic suite: passed in run `46208271521`.
- Backtest and evidence persistence: passed in run `46208319167`.
- Result manifest: persisted on main; registry disposition and this session report are included in the following atomic documentation commit.
- No queued or running BGCR task remains.

- Final atomic documentation commit: [c5ed933](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/c5ed93349544289626ce69f11b9f43871732339f), which updates the README, closes the registry entry and adds this report. Post-commit admission guard [#46208501636](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208501636) passed against that exact main commit.
