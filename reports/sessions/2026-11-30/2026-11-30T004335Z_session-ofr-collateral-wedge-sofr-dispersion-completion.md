# Session report — OFR collateral-rate wedge / SOFR tail-dispersion completion

- **Session ID:** session-ofr-collateral-wedge-sofr-dispersion-completion
- **Timestamp:** 2026-11-30T00:43:35Z
- **Main commit at verification:** 5cfe2f52524e3123d6295c03316ff3b5fa8a18d2
- **Objective:** Complete the admitted OFR collateral-wedge forecasting experiment, independently audit the persisted outputs, repair the demonstrated test-environment dependency issue and close the hypothesis under its frozen criteria.

## RESEARCH OUTPUT

Hypothesis QFR-2026-11-30-OFR-COLLATERAL-WEDGE-SOFR-DISPERSION-01 completed a real-data backtest.

- Backtest run: [46330294220](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330294220) — successful.
- Evidence persistence commit: [177fb104af02ab9c4e3894717e4863b091c9a308](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/177fb104af02ab9c4e3894717e4863b091c9a308).
- Result manifest: [result.json](../../generated/ofr-collateral-wedge-sofr-dispersion/46330294220/result.json).
- Derived source panel: [source_panel.csv](../../generated/ofr-collateral-wedge-sofr-dispersion/46330294220/source_panel.csv).
- Eligible forecast rows and predictions: [forecast_rows.csv](../../generated/ofr-collateral-wedge-sofr-dispersion/46330294220/forecast_rows.csv).
- Excluded dates and reasons: [excluded_rows.csv](../../generated/ofr-collateral-wedge-sofr-dispersion/46330294220/excluded_rows.csv).

The exact accepted preflight manifest Git blob SHA and all seven metadata/data/disclosure SHA-256 values matched at backtest time. All source requests returned HTTP 200. Coverage remained 2,155 paired OFR dates, 2,161 SOFR dates, no OFR null rows, two SOFR percentile-missing rows and zero revision-flagged SOFR rows.

## EMPIRICAL RESULT

**Disposition: SUPPORTED FORECASTING EVIDENCE — PROVISIONAL.** All four frozen support criteria passed.

| Partition | Baseline RMSE | Augmented RMSE | RMSE improvement |
|---|---:|---:|---:|
| Validation (410) | 0.04792396 | 0.04603525 | +3.9411% |
| Test (416) | 0.04164341 | 0.04060669 | +2.4895% |

- Validation MAE: 0.04175752 baseline versus 0.03933029 augmented.
- Test MAE: 0.03886475 baseline versus 0.03786279 augmented.
- Standardized wedge coefficient: +0.00361558.
- Test paired squared-error improvement, 95% moving-block bootstrap interval: [+0.00005666, +0.00010993] percentage-points squared; 2,000 replications, block length 20, seed 20261130.
- Eligible sample: 2,076; train 1,240 / validation 410 / test 416; 10 purged rows.
- 79 dates excluded: 20 insufficient 22-observation history, 6 insufficient forward horizon, 43 missing baseline SOFR percentile values, 10 missing future target percentile values.

The forecast-row CSV was independently parsed and the validation/test RMSE and MAE were recomputed from persisted predictions. Counts and metrics matched the result manifest to floating-point tolerance below 1e-12. The backtest workflow's dedicated deterministic test step passed.

## TEST INFRASTRUCTURE REPAIR

The first repository-wide admission-guard run [46330294194](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330294194) failed only because global unittest discovery imported the new NumPy-dependent test module before the guard workflow installed NumPy. The structural admission guard itself reported PASS; the full suite ran 144 tests and had one import error for missing NumPy, with four existing optional-dependency skips.

This was an execution-environment defect, not a hypothesis or empirical failure. The guard workflow now installs the same pinned NumPy version used by the backtest workflow. Repair and registry update commit: [5cfe2f52524e3123d6295c03316ff3b5fa8a18d2](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/5cfe2f52524e3123d6295c03316ff3b5fa8a18d2).

The repaired admission guard [46330591451](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330591451) completed successfully:
- RESEARCH_ADMISSION_GUARD=PASS
- 152 tests run
- 4 skipped for existing optional dependencies
- zero failures or errors

## SCIENTIFIC BOUNDARIES

The source is a current preliminary-series snapshot, not a complete archive of historical first-publication vintages. Historical preliminary revisions cannot be ruled out; the evidence tier therefore remains PROVISIONAL and the hypothesis is not independently validated. OFR collateral classes may not equal the securities ultimately allocated; OFR volume-weighted means and NY Fed volume-weighted medians cover different transaction populations. The result supports only the frozen incremental forecasting claim. It does not establish causality, strategy PnL, a trading edge or suitability for live use.

No parameter variations, holdout retuning or duplicate runs were used. The frozen hypothesis is closed early after its first valid empirical backtest.

## DAILY KPI

**2026-11-30 UTC: minimum achieved.** One materially distinct, preregistered real-data hypothesis backtest completed and its evidence-backed disposition was persisted. The source preflight itself was not counted as a backtest.

## NEXT

The next research cycle should discover a materially different, source-feasible mechanism. Do not tune this hypothesis or reuse its test sample. Existing parked JOLTS, TGA and FCM candidates remain unadmitted until their specific publication-time, vintage or source-access blockers are resolved; do not promote them based on partial source screens.
