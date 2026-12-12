# Session report — maintenance-margin downside-risk diagnostic (2026-12-12 23:35 UTC)

## Reconciliation
- Current active research assignment was issue #112; issue #99 is already closed.
- The exact task file was read and its required source artifact was recovered from GitHub Actions artifact 16212166674.
- Archive SHA-256 verified exactly: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- ZIP CRC passed; raw MEXC catalogue and per-symbol candle members were read offline.
- Exact Trend Quality predicate reconstructed 1,167 active cross-margin perpetuals from 1,180 catalogue records.

## Empirical work
The exploratory MEXC current maintenance-margin-rate / trailing downside-semivariance study is documented at [experiment results](../../../../research/experiments/20261213-maintenance-margin-downside-semivariance/RESULTS.md). The model-ready sample was 1,100 contracts with exactly 31 consecutive closes from 2026-11-07 through 2026-12-07; 67 contracts remain members but were not ready for this fixed window.

Baseline adjusted R² was 0.28346531; augmented adjusted R² was 0.31410964. The log(maintenanceMarginRate) coefficient conditional on raw typeLabel, quoteCoin and log(maxLeverage) was -0.60580702 (HC3 SE 0.08698885, p=3.30e-12; 95% CI [-0.77630204,-0.43531200]). A 5,000-replication within-stratum Freedman–Lane-style residual permutation gave p=0.00019996. Independent NumPy reconstruction matched the main coefficient, adjusted R² and HC3 standard error to floating-point precision.

## Disposition and process limitation
This is **TEST_COMPLETED_INCONCLUSIVE**, an exploratory cross-sectional calibration association only. The candidate was selected after an initial in-session descriptive regression preview, so the strict pre-outcome freeze required by issue #112 was not met. The nominal result is therefore not confirmatory. The current 2026-12-08 catalogue snapshot does not establish historical margin settings; cross-sectional common shocks, omitted contract attributes and survivor selection remain. No predictive, causal or trading-alpha claim is made.

The 1,167-member cohort retained all categories and quote/settlement denominations. No gaps were filled, no rows repaired, no protected 256-panel indices 584–730 accessed, no new market-data request or workflow dispatch made, and no trading or external automation changes occurred. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

## Handoff
Issue #112 remains open because the strict pre-outcome design-freeze requirement was not satisfied. Successor continuation is issue #113 and its task specification. The next agent must choose a genuinely different mechanism, freeze it before calculating relevant outcomes, execute and independently reproduce a new test, then reconcile/close issue #112 only when the original mandatory requirement is fully met.

The requested terminal wait of more than six minutes could not be performed: the terminal backend returned `StreamingExecNotEnabledContainerError` before starting a command. No wait duration is claimed.
