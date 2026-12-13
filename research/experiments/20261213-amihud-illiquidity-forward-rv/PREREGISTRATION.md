# Pre-outcome registration — Amihud illiquidity and five-session forward realized variance

**Frozen:** 2026-12-13 (UTC; exact commit timestamp is authoritative)  
**Source:** MEXC run 48133793141 / artifact 16212166674  
**Artifact SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Candidate screen and mechanism distinction

The selected mechanism is **price impact / illiquidity**: a given absolute return generated on low quote turnover may indicate greater price impact and weaker market depth, which could be associated with elevated subsequent realized variance. This is economically distinct from the prior turnover-surprise forecast (unexpected activity level), volume-conditioned downside pressure (signed return × turnover surprise), minimum-order feasibility (lot constraints), and funding interval/fee calibration (exchange terms). The predictor here is a trailing Amihud-style absolute-return-per-quote-turnover ratio; it is not a turnover surprise or a trading signal.

Two alternatives were screened but not selected: (1) cross-sectional dispersion of daily high-low range, too close to the already tested Parkinson/range-volatility family; (2) quote-turnover concentration, too close to the prior HHI/concentration family. No outcomes for the selected hypothesis were inspected before this freeze.

## Frozen hypothesis

**Directional prediction:** conditional on own-contract recent realized variance, higher trailing Amihud-style illiquidity predicts higher next-five-session realized variance.

For symbol (i), date (t), daily close-to-close return (r_{i,t}), and MEXC daily quote turnover (A_{i,t}):

[
ILLIQ_{i,t}=rac{1}{20}sum_{k=0}^{19}rac{|r_{i,t-k}|}{A_{i,t-k}}
]

The predictor is (log(10^8 	imes ILLIQ_{i,t})). The scale constant is fixed solely for numerical readability and does not change rankings or fitted information.

Target:

[
Y_{i,t}^{(5)}=sum_{j=1}^{5}r_{i,t+j}^{2}
]

The predictor is observable after the UTC daily candle at (t) closes; the target begins at (t+1). No funding field is used.

## Data, universe and chronology

- Reconstruct the exact 1,167 active cross-margin perpetual cohort using the README's frozen predicate from the pinned official MEXC catalogue snapshot. Keep all categories, quote coins and settlement coins.
- Preserve ragged histories. No interpolation, gap bridging, row repair, or outcome-based symbol selection.
- Verify archive SHA-256, ZIP CRC, coverage file hash, and each used candle member hash.
- Require a complete 20-observation illiquidity window, 28-observation HAR history and five consecutive forward target bars. A window crossing any missing UTC daily candle is invalid.
- Pre-outcome feasibility: 1,167 universe members; 1,071 symbols have at least one complete model row in the raw panel. The chronological split below is fixed; model-specific exclusions must be reported.
- Training predictor dates: 2021-01-29 through 2025-12-26 inclusive. The last five 2025 dates are purged so every training target ends no later than 2025-12-31.
- OOS predictor dates: 2026-01-01 through the last date with five complete forward bars in the pinned archive.
- OOS scoring is restricted to symbols with at least one eligible training row; symbols first becoming usable in OOS remain in universe accounting but are not scored. No re-fitting or parameter selection on OOS.

## Models and evaluation

Outcome is log five-session forward RV. Fit pooled OLS with symbol fixed effects using a within-symbol transformation. Baseline predictors are (log(RV_1)), (log(RV_7)), and (log(RV_{28})), each computed from consecutive returns through (t). The augmented model adds the single frozen log-ILLIQ predictor. No date fixed effects are used because future-date effects are unavailable at forecast time.

For each model, estimate training-only coefficients and per-symbol intercepts/means. Convert log forecasts to positive variance forecasts using a training-only Duan smearing factor; no OOS calibration. Compare baseline and augmented OOS mean date-level QLIKE as primary metric, with log-RMSE and OOS (R^2) as secondary metrics. Report the coefficient sign and uncertainty.

Primary uncertainty: paired circular seven-date block bootstrap of date-level mean QLIKE differences (augmented minus baseline), 5,000 replicates, fixed seed 20261213. Report the 95% percentile interval. The unit resampled is UTC date, preserving same-date cross-sectional dependence and short serial dependence. No strategy P&L or alpha claim.

## Decision rule

- **ADVANCE (forecast-only):** augmented QLIKE improves, the 95% block interval for augmented-minus-baseline loss is wholly below zero, and the illiquidity coefficient is positive.
- **REJECT:** the coefficient is non-positive with a 95% interval wholly at or below zero, or augmented QLIKE is materially worse with interval wholly above zero.
- **INCONCLUSIVE:** all other cases, including non-estimable uncertainty or contradictory metrics.

No tuning, alternative lookback, transform, split, or subgroup search is permitted after this freeze. A materially different question requires a new identity.

## Explicit limitations

Current-catalogue survivor conditioning remains. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. MEXC `amount` is used as the exchange's reported daily quote-turnover field; this is not a direct order-book spread/depth or executable price-impact observation. The study is a predictive diagnostic only. It does not establish causality, executable liquidity, net trading alpha, or strategy admission.

## Prohibitions

No new market-data requests, workflows/dispatches, future capture, trading/capital actions, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not access protected separate 256-panel candle indices 584–730. Do not alter the scheduled wake-up automation.
