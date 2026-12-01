# Closed hypothesis — QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01

- **Status:** CLOSED — REJECTED under the frozen forecasting specification
- **Closed (UTC):** 2026-12-01T08:19:30Z
- **Preregistration:** [QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01](PREREGISTERED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md)
- **Empirical run:** [#46604562016](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46604562016)
- **Source commit:** `24af6cea7745d716476cbf849b4a53bf8a893094`
- **Result manifest:** [result.json](../reports/generated/eia-regional-flow-futures-volatility/46604562016/result.json)
- **Session report:** [2026-12-01T081930Z](../reports/sessions/2026-12-01/2026-12-01T081930Z_session-eia-regional-flow-futures-volatility-disposition.md)

## Frozen empirical result

Execution completed without errors. The experiment is forecast-only, with a VERIFIED original-estimate EIA-912 feature source and a PROVISIONAL EIA NYMEX target source. The derived 45-day constant-maturity series is synthetic and non-executable.

Primary sample: 230 observations after HAR warm-up and boundary purges (139 train, 43 validation, 48 test). The standardized regional-dispersion coefficient is **-0.006341**. Validation RMSE improvement is **-0.2357%** and test RMSE improvement is **-0.2446%**. The mean paired test squared-error reduction is **-0.002552**, with a 95% circular moving-block-bootstrap interval of **[-0.005151, -0.000126]**.

The 2018-transition sensitivity has 236 observations after purges, a dispersion coefficient of **-0.006974**, and test RMSE improvement of **-0.3057%**. Only the minimum-sample support criterion passed; the other five frozen criteria failed. The augmented model worsened validation and test RMSE, and the bootstrap interval for loss reduction was entirely negative.

All 466 persisted forecast rows were independently recomputed. RMSE and MAE matched across all six variant/split groups; each realized-variance value exactly matched the sum of squares of its five persisted log returns.

## Red-team: event-time alignment

The standard EIA Weekly Natural Gas Storage Report is published Thursday at 10:30 a.m. ET. EIA's NYMEX natural-gas price history contains official daily closes at 2:30 p.m. ET. The frozen target uses the prior Wednesday 2:30 p.m. close as its baseline, so the first Wednesday-to-Thursday return starts about 20 hours before the regional predictor becomes public. The outcome window is therefore not a strictly post-release five-session forecast.

This timing defect does not rescue the frozen specification, which already fails its empirical support criteria. It further limits interpretation: the result must not be presented as a clean post-release forecast, causal effect, tradable edge or PnL result.

## Reopening policy

- Do not retune, shift the target on the same inspected sample, or rerun this closed specification.
- Do not reuse its validation/test observations for a post-hoc corrected-target claim.
- Any future investigation requires a new hypothesis identity and difficulty-adjusted timebox, an explicit forecast timestamp, a target interval wholly after that timestamp, independently justified target provenance and untouched confirmation data.
- The original preregistration, module, tests and empirical evidence remain immutable audit history. The empirical workflow is retired and the module fails closed when this closure record is present.
- The 2026-12-01 daily real-data backtest minimum was already met by distinct H.4.1 run [#46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461); this experiment was additional research, not quota-driven.
