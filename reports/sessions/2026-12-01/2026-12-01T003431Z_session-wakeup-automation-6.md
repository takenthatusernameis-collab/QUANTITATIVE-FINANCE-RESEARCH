# Session report — H.4.1 reserve-supply / Treasury curve-volatility completion and independent audit

- **Session ID:** session-wakeup-automation-6
- **Wake-up start (UTC):** 2026-12-01T00:34:31Z
- **Main at first inspection:** `372a989d9cc8e844e7913769c9ba1047b294cf40`
- **Objective:** follow the repository wake-up contract, reconcile the pending 2026-12-01 H.4.1 reserve-supply hypothesis, independently audit its persisted empirical result, and commit the final disposition.

## RESEARCH OUTPUT

The pending hypothesis, **QFR-2026-12-01-H41-RESERVE-SUPPLY-TREASURY-CURVE-VOL-01**, completed its first valid real-data backtest in [GitHub Actions run #46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). The final run's `backtest` and `persist-evidence` jobs both succeeded. Its result and derived datasets are stored under `reports/generated/h41-reserve-treasury-curve-volatility/46545607461/`.

**Disposition: CLOSED — REJECTED under the frozen forecasting specification.** This is a valid negative empirical result, not a source-feasibility failure.

## SOURCE AND SAMPLE VERIFICATION

- ALFRED WRESBAL initial-release feature: 465 observations, 2018-01-03 through 2026-11-25; exact value reconciliation to all 465 rows in the pinned official H.4.1 crosswalk.
- Five release-date metadata discrepancies remain visible. Effective availability follows the frozen conservative rule `max(official H.4.1 release date, ALFRED realtime_start_date)`; the largest observed ALFRED delay was seven days.
- Treasury official XML target: 2,227 observation dates from 2018-01-02 through 2026-11-30; all four maturities (2Y, 5Y, 10Y, 30Y) present on every accepted date; zero missing maturity values.
- Source acceptance is `PROVISIONAL_ACCEPTED`, not fully point-in-time validated. The Treasury target is a current archive snapshot without a complete immutable historical first-publication/revision archive. Most historical H.4.1 release metadata is date-only; one full Treasury session was skipped conservatively. Treasury par yields are fitted constant-maturity estimates, not executable prices.
- Alignment produced 369 eligible forecast observations and 96 exclusions; two additional boundary observations were purged. The chronological partitions are 220 train, 73 validation and 74 test observations. Test signals span 2025-02-14 to 2026-11-20; their target windows end 2026-11-30.

## FROZEN EMPIRICAL RESULT

| Measure | Train | Validation | Test |
|---|---:|---:|---:|
| Observations | 220 | 73 | 74 |
| Baseline RMSE | 0.765092 | 0.741870 | 0.615502 |
| Augmented RMSE | 0.756002 | 0.736752 | 0.619605 |
| RMSE improvement | +1.1881% | +0.6900% | -0.6666% |

Test MAE was 0.485931 for the baseline and 0.498406 for the augmented model. The standardized reserve-contraction coefficient was +0.120165.

The paired test squared-error improvement averaged -0.005067777. The preregistered 2,000-replication moving-block bootstrap (four weekly observations per block; seed 20261201) gave a 95% interval of **[-0.023101766, +0.011490688]**, which crosses zero.

Only two of the five frozen support conditions passed:
1. Minimum train/validation/test sample counts: PASS.
2. Positive standardized reserve-contraction coefficient: PASS.
3. Validation RMSE improvement at least 1%: FAIL (+0.690%).
4. Test RMSE improvement at least 1%: FAIL (-0.667%).
5. Strictly positive lower bound of the paired test-loss interval: FAIL.

All five conditions were required. The result is therefore rejected. The positive coefficient alone does not establish incremental forecasting value.

## INDEPENDENT AUDIT

I reconstructed the test metrics from every one of the 74 persisted rows in `forecast_rows.csv`, rather than copying the manifest metrics:

- Baseline RMSE: 0.6155016674620225.
- Augmented RMSE: 0.6196047770930451.
- Baseline MAE: 0.4859306766402905.
- Augmented MAE: 0.4984056554205901.
- RMSE improvement: -0.006666285158806219.
- Mean paired squared-error improvement: -0.005067777147991887.

These reproduce the result manifest to floating-point precision. I also reviewed the implementation's frozen train-only standardization/OLS fit, chronological split and purges, and moving-block bootstrap settings. The workflow's deterministic hypothesis-test step passed in the final run.

Earlier attempts are not additional research:
- [Run #46545109701](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545109701) completed a source preflight but recorded `source_acceptance=NOT_ACCEPTED` and `backtest_status=NOT_RUN`; it is not a backtest.
- [Run #46545390833](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545390833) and admission-guard run [#46545390854](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545390854) failed at the deterministic-test step. The later final run #46545607461 and its admission guard #46545607446 succeeded. Failed attempts and the final successful run are not counted as multiple hypotheses.

No parameter retuning, holdout reuse, strategy ranking, live order or capital deployment occurred.

## HYPOTHESES / RANKING

The registry now records the H.4.1 hypothesis as **CLOSED — REJECTED** with its source status, sample sizes, metrics, confidence interval and limitations. It is not ranked as a strategy. A volatility forecast is not a trading strategy.

## DAILY KPI

**2026-12-01 minimum met:** the final run #46545607461 is one genuinely new, preregistered, real-data hypothesis backtest. Earlier source-only runs and failed test attempts are not counted. No duplicate or cosmetic parameter-only experiment was launched.

## CHANGED

- Updated `research/HYPOTHESIS-REGISTRY.md` from backtest-pending to the final rejected disposition.
- Replaced the README's pending H.4.1 task entry with the verified empirical result and limitations.
- Added this timestamped session report.
- Preserved the original preregistration, code, tests, source artifacts, forecast rows and result manifest unchanged.

## VERIFIED / UNVERIFIED

**VERIFIED:** current main contained the final run's result and all derived panels; the final Actions backtest and evidence-persistence jobs succeeded; persisted test-row metrics independently reproduce the manifest; the admission guard succeeded on the final admitted source commit.

**UNVERIFIED / LIMITATIONS:** immutable historical Treasury target vintages and exact intraday historical H.4.1 publication times remain unavailable. This prevents upgrading the evidence beyond PROVISIONAL and limits interpretation to the frozen forecasting test.

## RESEARCH VS. OPERATIONS

The session closed and audited an already admitted experiment. Most effort was result reconstruction and durable reporting, not new infrastructure. No additional hypothesis was started because the daily minimum was satisfied and no distinct, immediately executable research candidate had been independently established in this session.

## NEXT

Discover a materially distinct mechanism and assess its data and target feasibility before admission. Do not revive this rejected hypothesis through threshold, lag, maturity, window or parameter variations, and do not reuse its test partition. Preserve the result as negative evidence. Research remains paper-only; no live trading or capital deployment is authorized.
