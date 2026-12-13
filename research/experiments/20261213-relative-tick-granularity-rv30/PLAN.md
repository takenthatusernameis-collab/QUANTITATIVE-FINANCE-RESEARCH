# Pre-outcome freeze — relative tick granularity and trailing realized variance

**Identity:** 2026-12-13-mexc-relative-tick-granularity-rv30  
**Status:** frozen before calculating any return/volatility outcome.  
**Input:** MEXC run 48133793141, artifact 16212166674, archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Comparative candidate screen (0–2 per component)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS/measurement feasibility | Materiality | Total / 12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Relative tick granularity (priceUnit / reference close) vs trailing 30-session RV | 2 | 2 | 1 | 2 | 2 | 1 | **10** |
| Volume-unit granularity (volUnit / observed daily volume) vs turnover discreteness | 1 | 2 | 1 | 2 | 2 | 0 | 8 |
| Minimum/maximum order-volume constraints vs realized volatility | 1 | 2 | 1 | 2 | 2 | 1 | 9 |

The selected mechanism is market-microstructure price-grid granularity. Coarser relative tick size is hypothesized to be associated with lower measured close-to-close RV because a coarser price grid can suppress small observed price changes. This is a directional, cross-sectional calibration hypothesis, not a causal or trading claim. The single current catalogue snapshot prevents historical tick-rule attribution.

## Frozen specification

- **Universe:** exact 1,167 active cross-margin perpetual contracts reconstructed from the 1,180-record official MEXC catalogue snapshot; no category or quote filter.
- **Model-ready sample:** require valid positive `priceUnit`, valid positive reference close, and 31 consecutive valid daily closes from 2026-11-07 through 2026-12-07 inclusive. Retain all other contracts in universe membership and report reason-coded readiness.
- **Feature:** (x_i=\log(priceUnit_i / close_{i,2026-12-07})), the log relative tick size at the final observed close.
- **Target:** (y_i=\log(\sum_{t=2026-11-08}^{2026-12-07} r_{i,t}^2)), where each return is the log close-to-close return between consecutive UTC daily bars. Do not bridge gaps, interpolate or repair quarantined rows.
- **Baseline:** OLS with intercept, raw MEXC `typeLabel` fixed effects, `quoteCoin` fixed effects, log reference close, log(maxLeverage), and log(maintenanceMarginRate).
- **Augmented:** identical sample and baseline controls plus (x_i).
- **Prediction:** relative tick coefficient is negative.
- **Primary metric:** incremental adjusted R² and HC3 coefficient/SE/95% CI.
- **Uncertainty:** 5,000 within-`typeLabel × quoteCoin` residual permutations using seed 20261213, plus-one two-sided p-value. Report stratum sizes and the limitations of cross-sectional dependence.
- **Chronology:** the feature is a 2026-12-08 catalogue snapshot and target ends 2026-12-07. Therefore this is contemporaneous retrospective association only; no historical point-in-time or predictive interpretation is allowed.
- **Decision:** exploratory ADVANCE only if coefficient is negative, permutation p<0.05 and adjusted R² increases; REJECT if coefficient is positive or adjusted R² decreases; otherwise INCONCLUSIVE. Even ADVANCE means descriptive calibration association only, never alpha.
- **Integrity:** exact artifact/member hashes; 1,167 membership; all categories and quote/settlement denominations; 6 quarantined candle rows remain excluded; no use of protected separate 256-panel indices 584–730.

## Explicit limitations

Current `priceUnit` does not prove historical tick-size settings. The cohort is current-active and potentially survivorship-selected. Cross-sectional contracts share market shocks; HC3 and within-stratum permutation do not fully remove dependence. This study is not causal evidence, a forecast, or a trading strategy. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
