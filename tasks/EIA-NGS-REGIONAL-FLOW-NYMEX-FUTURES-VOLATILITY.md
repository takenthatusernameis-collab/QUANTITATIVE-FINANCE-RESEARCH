# Admitted research task — EIA regional-flow dispersion and NYMEX futures volatility

- **Hypothesis ID:** QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01
- **Status:** CLOSED — REJECTED under frozen forecasting criteria; post-release target-alignment defect also identified
- **Started (UTC):** 2026-12-01T07:40:41Z
- **Difficulty:** MEDIUM
- **Maximum substantive cycles:** 4
- **Implementation deadline (UTC):** 2026-12-03T07:40:41Z
- **Final research conclusion deadline (UTC):** 2026-12-06T07:40:41Z
- **Canonical preregistration:** [QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01](../research/PREREGISTERED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md)

## Objective

Test whether cross-sectional dispersion in first-release regional working-gas stock growth rates improves five-session 45-day constant-maturity NYMEX futures realized-variance forecasts beyond aggregate storage flow, month-of-year effects, sample regime and HAR-RV.

The feature source is the public original-estimate EIA-912 archive. The target is the EIA-published official NYMEX daily close transformed into a synthetic, non-executable 45-day constant-maturity series. This is forecast-only; no PnL or strategy claim is allowed.

## Required cycles

1. **Source and admission audit:** verify the exact preflight manifest, performance-evaluation release-calendar evidence, 2018 transition counts, target coverage and source hashes. Preserve the failed ALFRED spot task as closed.
2. **Implementation and deterministic validation:** implement first-release regional flow rates, target-window parity against the existing source preflight, HAR baseline/augmented OLS models, purged chronological splits and block-bootstrap inference. Run deterministic tests before network retrieval.
3. **Real-data empirical run:** execute once on the frozen target and feature definitions. Preserve exact forecasts, exclusions, source hashes and metrics. Do not retune.
4. **Red-team and disposition:** independently reproduce the reported metrics from persisted forecasts; verify leakage, time alignment, sample regime and transition sensitivity; update registry, README and session report.

## Stop conditions

- Any current-vintage storage input, missing regional stock, invalid previous stock, target gap, duplicate or unverified time alignment fails closed.
- Do not use DHHNGSP ALFRED, Refinitiv spot data, paid feeds or another futures vendor.
- Do not use the six 2018 transition windows in the primary sample; include them only in the frozen sensitivity.
- Do not claim a tradable continuous contract: the 45-day target is synthetic.
- No extension, retuning or alternative target after validation/test inspection.
- At the earlier of four substantive cycles or the final deadline, close under the preregistered criteria. Unresolved source/implementation/execution work is INCONCLUSIVE/INFEASIBLE, not a performance rejection.

## Current evidence

The preceding source preflight constructed 259 complete five-session futures windows (2015-12-03 through 2024-03-21 releases), with 2,115 45-day constant-maturity price observations (2015-11-18 through 2024-04-05). Six eligible windows fall in the 2018 sample transition and are excluded from primary estimation. The 2024 sample transition occurs after the target history ends. The EIA 2014-2016, 2017-2019 and 2020-2022 performance evaluations each report that releases followed the established schedule; the 2023 systems-upgrade delay is separately documented and excluded.

Target-history correction policy remains unverified, so the evidence tier is provisional and strictly forecast-only.


## Final disposition — closed 2026-12-01T08:19:30Z

**Empirical run:** [#46604562016](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46604562016), exact source commit `24af6cea7745d716476cbf849b4a53bf8a893094`. Both forecast and evidence-persistence jobs succeeded. The result is `execution_status=COMPLETED`, `source_acceptance=PROVISIONAL_ACCEPTED` for this forecast experiment, `evidence_tier=PROVISIONAL`, and `disposition=REJECTED — FROZEN FORECASTING SPECIFICATION`.

- Primary: 230 observations after HAR warm-up and purges (139 train, 43 validation, 48 test). Standardized regional-dispersion coefficient **-0.006341**. Validation RMSE improvement **-0.2357%**; test RMSE improvement **-0.2446%**.
- Paired test squared-error-reduction bootstrap: mean **-0.002552**, 95% circular moving-block interval **[-0.005151, -0.000126]**.
- 2018-transition sensitivity: 236 observations after purges; coefficient **-0.006974**; test RMSE improvement **-0.3057%**.
- Only the minimum-sample criterion passed; the other five frozen support criteria failed. The augmented model worsened validation and test RMSE, and the bootstrap interval for loss reduction was entirely negative.
- All 466 persisted forecast rows were independently recomputed. The six train/validation/test RMSE and MAE sets matched the result manifest; each realized-variance value exactly matched the sum of squares of its five persisted log returns.

### Red-team timing defect

The EIA Weekly Natural Gas Storage Report is normally released Thursday at 10:30 a.m. ET ([official EIA schedule](https://irtest.eia.gov/ngs/schedule.html); [EIA methodology](https://ir.eia.gov/ngs/methodology.html)). EIA's NYMEX natural-gas series is the official 2:30 p.m. ET close ([EIA futures definitions and notes](https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp)). The frozen target uses the prior Wednesday 2:30 p.m. close as baseline, so its first Wednesday-to-Thursday return starts about 20 hours before the regional feature is published. It is therefore not a strictly post-release five-session forecast. This does not change the frozen empirical rejection; it further limits interpretation.

No same-sample target shift, retuning or retest is authorized. A future study must receive a new hypothesis ID and timebox, define the information timestamp and target interval wholly after it, establish independent target provenance, and use untouched confirmation data. The existing validation/test observations are not available for a post-hoc corrected-target claim.

The empirical workflow was retired. The preserved module now fails closed when its closure record exists. The preregistration, code, tests, result manifest and forecast CSVs remain for audit. The 2026-12-01 daily real-data backtest minimum was already met by distinct H.4.1 run [#46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461); this experiment was additional research, not quota-driven.
