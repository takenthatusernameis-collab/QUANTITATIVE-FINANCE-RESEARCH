# Session report — 2026-12-13 relative tick granularity / RV30

## Execution and wait
The requested pre-execution refinement period was completed using repeated short terminal sleeps totaling more than six minutes. The task was reconciled against the live README, issue #112, continuation issue #113 and the experiment registry before execution.

## Candidate screen and freeze
Three candidates were scored in the committed pre-outcome plan. Relative tick granularity ranked first (10/12), ahead of order-volume limits (9/12) and volume-unit granularity (8/12). The selected hypothesis and all thresholds were committed in [PLAN.md](../../research/experiments/20261213-relative-tick-granularity-rv30/PLAN.md) before return/volatility outcomes were calculated.

## Artifact
Downloaded existing GitHub Actions artifact 16212166674 from run 48133793141 using the GitHub artifact-download connector. No workflow was dispatched and no MEXC request was made. Local SHA-256 matched the frozen archive hash exactly; ZIP CRC passed.

## Empirical result
The exact 1,167 active cross-margin universe was reconstructed from 1,180 MEXC perpetual catalogue records. All category and quote denominations were preserved. 1,100 contracts had 31 consecutive daily closes from 2026-11-07 through 2026-12-07; 67 remained in the universe but were not model-ready. Six source-quarantined malformed rows were not repaired.

The cross-sectional regression of log RV30 on raw typeLabel and quoteCoin fixed effects, log close, log(maxLeverage), log(maintenanceMarginRate), and log relative tick size found a **positive** log-relative-tick coefficient +0.180146 (HC3 SE 0.042258; 95% CI [+0.097321,+0.262971]; p=0.000020). Adjusted R² increased 0.337430 → 0.352944. The 5,000-replication within-stratum residual permutation p-value was 0.000200. Unadjusted Spearman rho was +0.453934.

The frozen directional prediction was negative. The positive estimate contradicts it; disposition is **TEST_COMPLETED_REJECT**. The increase in adjusted R² does not override the directional decision.

## Independent reproduction
A second implementation parsed the ZIP/GZIP/CSV using Python standard-library readers, constructed the design matrix explicitly, and computed OLS/HC3 with NumPy. It reproduced N, adjusted R², coefficient, HC3 SE/CI, permutation p-value, null quantiles and stratum sizes to floating-point precision. The runners and audit are committed in the experiment directory.

## Governance
The experiment is a current-snapshot cross-sectional calibration association only. The 2026-12-08 catalogue's priceUnit does not establish historical tick rules over the preceding return window. Cross-sectional common shocks, omitted contract attributes and current-active survivorship remain. No causal, predictive or trading-alpha claim is made. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

Issues #112 and #113 are closed as completed after the pre-outcome freeze, empirical test and independent reproduction. A new distinct task is issued as #114. No new MEXC requests, workflow dispatches, future data capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes occurred.
