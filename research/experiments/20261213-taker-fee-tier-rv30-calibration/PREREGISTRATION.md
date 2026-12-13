# Pre-outcome preregistration — MEXC taker-fee tier and trailing realized variance

**Experiment ID:** 20261213-taker-fee-tier-rv30-calibration  
**Parent assignment:** issue #120  
**Freeze commit:** created before calculating the RV30 outcome  
**Start:** 2026-12-13T13:45:30Z  
**Hard deadline:** 2026-12-18T13:45:30Z (MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first)  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Claim class:** exploratory current-snapshot cross-sectional calibration association only; not a historical forecast, causal effect or trading alpha.

## Candidate screen and first-candidate feasibility closure

| Candidate | Plausibility | Distinctness | Point-in-time validity | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Squared-return contribution concentration → five-session forward cross-sectional RV | 2 | 2 | 2 | 2 | 0 | 1 | 9 | Infeasible under frozen 80% cohort coverage rule; only 94 dates qualified, all 2026-09-06 through 2026-12-08, insufficient chronological train/OOS history |
| Current MEXC taker-fee tier → trailing RV30, conditional on quote group, leverage and within-category permutation | 1 | 2 | 1 | 2 | 2 | 1 | **9** | Selected |
| Maker/taker fee wedge → trailing downside semivariance | 1 | 1 | 1 | 2 | 2 | 1 | 8 | Not selected; highly overlapping exchange-fee schedule mechanism and downside-semivariance outcome |

Scores are ordinal research-priority judgments, not probabilities. The selected fee feature is a current catalogue snapshot; historical fee schedules are unavailable in the pinned evidence. The claim is therefore descriptive calibration only.

## Hypothesis

Contracts with higher current MEXC taker-fee rates are associated with lower trailing 30-session realized variance, conditional on quote denomination and maximum leverage. Proposed mechanism: higher aggressive-trading costs may discourage marginal speculative turnover and be associated with less volatile contracts. This mechanism is tentative and may be confounded by product/category assignment; no causal interpretation is permitted.

## Frozen cohort and source

1. Verify archive SHA-256 and ZIP CRC.
2. Rebuild exact 1,167 active cross-margin membership: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol.
3. Preserve all 1,167 cohort members and all categories, quote coins and settlement coins in the audit. No category or quote membership exclusions.
4. Verify all 1,167 candle-member SHA-256 values against `coverage.csv`.
5. Use the complete-window rule: 31 consecutive valid UTC daily closes from 2026-11-07 through 2026-12-07, yielding 30 close-to-close log returns. No interpolation, gap bridging, row repair or performance-based selection. Model readiness is determined without outcome inspection.
6. Retain the source's six quarantined malformed rows as quarantined; do not restore or repair them.

## Frozen feature, outcome and model

- Feature: current catalogue `takerFeeRate`, transformed as `log1p(10000 * takerFeeRate)`; rates must be finite and nonnegative. Missing/invalid remains missing, never zero.
- Outcome: `log(mean(r_i,d^2)` over the 30 complete daily close-to-close log returns for each symbol.
- Baseline OLS: intercept + quoteCoin fixed effects + log(1 + maxLeverage).
- Augmented OLS: baseline plus the transformed taker-fee feature.
- Primary inference: HC3 standard error and two-sided 95% interval for the fee coefficient. The frozen directional prediction is negative.
- Secondary inference: 5,000 residualized-feature permutations within raw `typeLabel × quoteCoin` strata, seed 20261213. Permute only strata with at least five observations and nonconstant feature; report all omitted small strata and do not claim the permutation represents the full conditional null when strata are omitted.
- Report n, readiness, fee-tier distribution, outcome distribution, coefficient, HC3 interval, adjusted R², permutation p-value, influence/leverage diagnostics, and category/quote/settlement representation.

## Decision rule

- ADVANCE (descriptive calibration only) only if the fee coefficient is negative, its HC3 95% interval is wholly below zero, permutation p ≤ 0.05, and influence analysis shows no small set of symbols dominates.
- REJECT if the interval is wholly above zero or the point estimate materially opposes the frozen direction with adequate precision.
- Otherwise INCONCLUSIVE. If HC3 is non-estimable, retain that disposition; do not silently drop a singleton, collapse categories, change controls or replace HC3 after seeing outcomes.

## Limitations and safeguards

The fee schedule is observed only at the 2026-12-08 catalogue snapshot. No historical fee changes, realized trading intensity, order-book depth, spreads or execution outcomes are established. Fee tiers may be assigned by product/category and confounded by omitted characteristics. This is not a forecast, causal estimate, trading signal or alpha claim.

Do not access the protected separate 256-contract panel or candle indices 584–730. No new MEXC/other-venue requests, workflow edits/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Keep source and historical-universe acceptance NOT_ESTABLISHED.

After outcome calculation, create a materially separate standard-library/NumPy reproduction of cohort counts, used-member hashes, fee feature, regression coefficient, HC3 interval, adjusted R², permutation p-value and influence checks.
