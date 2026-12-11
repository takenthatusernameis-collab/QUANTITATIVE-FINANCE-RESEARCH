# Frozen plan — MEXC contract-age volatility decay

**Frozen before outcome calculation:** 2026-12-11 UTC  
**Input:** run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Cohort:** 1,167 active MEXC cross-margin perpetuals; exact predicate `state==0 && apiAllowed==true && positionOpenType==3`.

## Candidate comparison
1. Contract-age volatility decay after MEXC contract opening (selected).
2. Post-opening cumulative return drift (not selected; overlaps prior momentum/reversal mechanisms and the existing exchange-listing return literature).
3. Funding-rate change around opening (infeasible as a predictor because settlement timestamps do not establish publication availability).

Prior exchange-listing event studies document price reactions, but do not establish this MEXC perpetual volatility result: Ante (2019), https://doi.org/10.13140/RG.2.2.19924.76161; Ante & Meyer (2021), https://doi.org/10.1007/s10203-021-00323-0.

## Frozen hypothesis
Among current active MEXC cross-margin perpetual contracts with a nonzero official openingTime and sufficient consecutive post-opening candles, the first seven complete post-listing daily close-to-close returns have greater realized variance than the immediately following seven returns, consistent with a transient price-discovery/attention phase.

Opening-day partial candle is excluded. Bar 0 is the first UTC daily candle open strictly after the UTC day containing openingTime. Use its close as the initial price, then 14 consecutive close-to-close returns from the next 14 bars. Require 15 consecutive OHLC-valid daily bars. No gaps are bridged, filled, interpolated or repaired.

Per contract:
`L_i = log(sum(r[1:7]^2) / sum(r[8:14]^2))`.

Primary statistic: mean (L_i). Prediction: positive. Paired contract bootstrap: 10,000 resamples, seed 20261211; percentile 95% CI. Also report median, positive share and one-sided sign test. Category and quote counts are descriptive only; no subgroup tests.

The full 1,167-member cohort remains visible. Event eligibility is a separate model-readiness field. Preserve every category and quote denomination. Current-active survivor selection and current-catalogue openingTime metadata impose substantial selection limitations. This is an exploratory event study, not a causal claim, trading strategy, accepted historical-universe result or evidence of executable alpha.

Decision: ADVANCE only if the mean is positive, the 95% bootstrap interval is entirely above zero, median is positive and one-sided sign test p<0.05; otherwise reject/inconclusive per frozen criteria. No window changes or subgroup selection.