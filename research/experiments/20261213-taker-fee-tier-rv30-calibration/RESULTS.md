# Results — MEXC taker-fee tier versus trailing RV30

**Disposition: TEST_COMPLETED_ADVANCE (descriptive calibration only).** The frozen directional association is negative, the full-sample HC3 interval is below zero, the preregistered within-stratum permutation test is significant, and leave-one-out influence checks preserve the sign. This is not a historical forecast, causal effect, execution claim or trading alpha.

## Data integrity and cohort

- Source: MEXC run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Exact active cross-margin predicate reproduced 1,167/1,180; all 1,167 selected candle-member hashes matched `coverage.csv`.
- All 1,167 cohort members remain in the audit. The 67 instruments without the frozen 31-close window remain in membership and are not model-ready; no gap was bridged, row repaired or symbol selected by outcome.
- Model-ready window: 31 consecutive closes from 2026-11-07 through 2026-12-07, yielding 30 log returns; n=1,100.
- Six malformed source rows remain in the source quarantine and were not restored.

## Frozen model and primary result

Feature: `log1p(10000 × takerFeeRate)`, where the fee rate is the current 2026-12-08 MEXC catalogue snapshot. Outcome: log mean squared 30-session daily close-to-close log return.

Baseline controls: intercept, quoteCoin fixed effects and log(1 + maxLeverage). Augmented model adds the transformed taker fee feature.

- Baseline adjusted R²: **−0.002062**.
- Augmented adjusted R²: **+0.031805**.
- Fee coefficient: **−0.707082**.
- HC3 standard error: **0.129022**.
- HC3 95% interval: **[−0.959960, −0.454204]**.
- 5,000 within-raw-typeLabel × quoteCoin residualized-feature permutations, seed 20261213: one-sided negative-tail **p=0.000200**.
- Permutation support: five strata, sizes 10, 15, 36, 687 and 339; 1,087 of 1,100 observations. The 13 observations in strata smaller than five were not permuted. This limits the permutation null to the supported strata and is disclosed.

The primary coefficient is negative and statistically separated from zero under the frozen HC3 rule. The permutation check is directionally consistent but does not establish causality or remove all category confounding.

## Influence and category sensitivity

- Maximum leverage: 0.10246.
- Largest Cook's distance: 0.07097 (USDC_USDT).
- Leave-one-out fee coefficients after removing the five highest-Cook's-distance observations (USDC_USDT, SPX500_USD1, WLFI_USD1, EVAA_USDT and SOXL_USD1) remained negative: −0.65781 to −0.69922. An additional PGSTOCK_USDT leave-one-out check was −0.73558.
- A separately labelled sensitivity adding raw typeLabel fixed effects and excluding only the singleton typeLabel=3 observation for estimability (n=1,099) produced coefficient −0.64355, HC3 95% interval [−0.87449, −0.41261]. This is not a replacement primary sample or permission to drop the singleton silently.

Model-ready composition:
- raw typeLabel: 0=748, 2=347, 4=4, 3=1;
- quoteCoin: USDT=1,028, USDC=41, USD1=21, USD=10;
- settlement: USDT=1,028, USDC=41, plus 10 single-contract denominations (LTC, XRP, DOGE, ADA, SOL, ETH, LINK, AVAX, BTC, SUI).

Fee tiers among model-ready instruments: 0=153, 0.0001=15, 0.0002=862, 0.0004=70.

## First candidate not selected

The distinct squared-return contribution concentration candidate had only 94 UTC dates meeting its frozen 80% coverage rule (934/1,167), 2026-09-06 through 2026-12-08. This left too little chronological OOS support for the intended five-session target and seven-date block uncertainty design. No target outcomes were calculated for it; it was not re-windowed or weakened.

## Interpretation and limitations

The current taker-fee schedule is observed only at the 2026-12-08 catalogue snapshot. Historical fee changes, realized trading intensity, order-book depth, spreads, fills and execution outcomes are not established. The fee tier may be assigned by product/category and confounded by omitted characteristics. The primary model controls quote denomination and max leverage; the stratified permutation conditions on raw typeLabel × quoteCoin only in five sufficiently populated strata. This is an exploratory cross-sectional calibration association, not evidence that fees cause lower volatility or that a fee-based signal is tradable.

Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.
