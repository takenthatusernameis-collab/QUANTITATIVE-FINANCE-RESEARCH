# Preregistration — raw typeLabel 0 to typeLabel 2 next-session return spillover

**Experiment ID:** `20261214-type-label-cross-market-lead-lag`  
**Status:** FROZEN BEFORE OUTCOME CALCULATION  
**Pinned source:** MEXC run `48133793141`, artifact `16212166674`, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Economic mechanism

Test a directional cross-market information-transmission mechanism: whether the cross-sectional median daily return of MEXC raw `typeLabel=0` USDT perpetuals contains incremental information about the next adjacent UTC day's cross-sectional median return of raw `typeLabel=2` USDT perpetuals, beyond the target label's own prior-day aggregate return.

The labels are used exactly as exchange metadata. This study does not assume that either label is a homogeneous economic asset class. It makes no causal claim.

## Frozen cohort and timing

- Use the exact active cross-margin predicate: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol.
- Restrict the paired time-series analysis to quoteCoin USDT and raw labels 0 and 2, solely to preserve a common quote numeraire and a two-group comparison.
- Keep every matching catalogue symbol in cohort accounting. Do not select by familiarity, liquidity, return, or observed outcome.
- For each symbol, calculate a close-to-close log return only when both bars are valid and their UTC timestamps differ by exactly 86,400 seconds. Never bridge gaps, interpolate, or forward-fill.
- For each label/date, calculate the cross-sectional median only when at least 20 eligible symbol returns are present. Dates must meet this threshold for both labels.
- Predictor date t must have a target at t+86,400 seconds. No non-adjacent target substitution.
- Use only the pinned archive. No new market-data requests.

## Hypothesis and baseline

**Primary directional hypothesis:** raw typeLabel 0 aggregate return at t has a positive incremental association with raw typeLabel 2 aggregate return at t+1, beyond raw typeLabel 2 aggregate return at t.

Baseline forecast: expanding-window OLS with intercept and target-label own lagged aggregate return.

Augmented forecast: same expanding-window OLS plus source-label 0 lagged aggregate return.

The primary comparison is date-level OOS MSE, with lower loss preferred. Secondary diagnostics: cross-lag coefficient, HAC(7) uncertainty, and the reverse direction (label 2 to label 0) as explicitly secondary only.

## Split and inference

- Chronologically order all eligible adjacent-date rows.
- First 60% (floor) is initial training; remaining 40% is OOS.
- Refit expanding-window OLS at each OOS origin using only information available through t.
- Primary uncertainty: circular moving-block bootstrap of paired OOS date-level squared-loss differences, block length 7, 5,000 draws, fixed seed 20261214.
- Report the full effective date count, OOS count, label-specific symbol counts, and any missingness.
- No parameter search, lag search, subgroup search, or post-outcome change to the primary direction, threshold, split, or metric.

## Decision rule

- ADVANCE only if the augmented OOS MSE is lower and the 95% block-bootstrap interval for augmented-minus-baseline MSE is wholly below zero, with the primary cross-lag coefficient positive under HAC(7).
- REJECT if the augmented OOS MSE is higher and the interval is wholly above zero, or if the primary coefficient is significantly non-positive.
- Otherwise INCONCLUSIVE.
- A forecast association is not a strategy, causal effect, or validated trading alpha.

## Feasibility / uncertainty caveat

The cohort is current-catalogue survivors and the raw MEXC catalogue does not establish historical delistings. TypeLabel 2 may have a shorter common history than typeLabel 0. The independent units are daily aggregate observations, not the thousands of underlying contracts; effective inference must therefore be based on dates and block dependence, not symbol count. If fewer than 250 eligible paired dates or fewer than 100 OOS dates remain after the frozen rules, report infeasibility/inconclusive without weakening the rules.

## Explicit exclusions

Do not reinterpret this as ordinary same-day correlation/commonality. The primary question is a strictly lagged, directional, cross-label return-transmission forecast. Do not use funding because settleTime does not establish publication/availability time. Do not use protected separate 256-panel indices 584–730.

