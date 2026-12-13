# Candidate screen / feasibility note — cross-sectional volatility-contribution concentration

**Status: NOT SELECTED BEFORE OUTCOMES; NO TARGET OUTCOMES CALCULATED.** The 80% coverage screen yielded only 94 dates (2026-09-06 through 2026-12-08) out of the pinned 1,167-member cohort. A 70/30 chronological split with a five-session target purge would leave a very small exploratory OOS date-block sample for the planned seven-date uncertainty procedure. The candidate was bypassed without changing the coverage threshold, target horizon or uncertainty method. The separate taker-fee calibration candidate was frozen in its own preregistration.

**Experiment ID:** 20261213-cross-sectional-volatility-concentration-forward-market-rv  
**Parent assignment:** issue #120  
**Start:** 2026-12-13T13:45:30Z  
**Hard deadline:** 2026-12-18T13:45:30Z (MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first)  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Claim class:** exploratory cross-sectional predictive diagnostic; not a strategy, causal claim or trading alpha.

## Candidate screen (before outcome calculation)

Scores are ordinal 0–2 judgments, not probabilities.

| Candidate | Plausibility | Distinctness | Point-in-time validity | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Cross-sectional concentration of squared-return contributions → forward cross-sectional RV | 2 | 2 | 2 | 2 | 0 | 1 | **9** | Not selected: only 94 eligible dates; no outcomes computed |
| Cross-sectional co-exceedance / downside-tail breadth → forward RV | 2 | 1 | 2 | 2 | 2 | 1 | 10 | Not selected; overlaps tested tail-event incidence and downside breadth |
| Cross-sectional dispersion of signed returns → forward aggregate return/RV | 2 | 0 | 2 | 2 | 2 | 1 | 9 | Excluded; close to prior return-dispersion/commonality tests |

The candidate mechanism is risk-contribution concentration, not notional/turnover concentration, return dispersion, average pairwise correlation, or a volatility estimator. It was not admitted because its available date count was too small for the planned chronological/block design. No outcomes were calculated and no threshold was weakened.

## Hypothesis (not tested)

When a small subset of MEXC contracts accounts for an unusually large share of the cross-section's realized squared-return contribution on day t, the following five-session cross-sectional realized variance is higher than predicted by the recent level and memory of cross-sectional realized variance alone.

Economic mechanism: concentration of realized risk contributions may indicate fragility or localized stress that can propagate into broader market risk. This is a falsifiable predictive hypothesis, not a causal contagion claim.

## Frozen source, cohort and integrity

1. Verify the exact archive SHA-256 above and ZIP CRC before parsing.
2. Rebuild the 1,167 active cross-margin cohort from the pinned catalogue using exactly: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty `symbol`. Preserve all 1,167 members and all categories, quote coins and settlement coins in the cohort audit.
3. Verify every used candle member SHA-256 against `coverage.csv`; validate timestamps and OHLC invariants. Exclude only exact quarantined rows already identified by the source; never repair or interpolate.
4. Daily return for symbol i on date t is log(close_t / close_(t-1)) only when both bars are consecutive UTC daily observations. A gap invalidates that return; never bridge it.
5. The research panel is the fixed 1,167-member current-catalogue survivor cohort, not a complete historical MEXC universe. Keep source and historical-universe acceptance NOT_ESTABLISHED.

## Proposed feature and target (not evaluated)

For each UTC date t, require at least 80% of the fixed cohort (934 of 1,167) to have a valid consecutive close-to-close return. The date's cross-sectional realized variance is the arithmetic mean of squared returns across those valid cohort members. Report daily coverage count and category/quote/settlement composition; do not performance-filter symbols.

Feature at t: concentration of squared-return contributions, measured as the Herfindahl share concentration
`H_t = sum_i (r_{i,t}^2 / sum_j r_{j,t}^2)^2`.
Require positive finite denominator and the same ≥934 valid returns. Higher H means a smaller number of instruments account for more of that day's observed squared-return mass. This is a concentration diagnostic, not portfolio HHI or notional HHI.

Target: mean of the five next daily cross-sectional realized-variance observations, t+1 through t+5. Each target date must independently satisfy the same ≥934 coverage rule. No overlap between feature date and target window.

## Proposed model and validation (not executed)

- Baseline: date-level OLS with intercept and log cross-sectional RV lags at t, t−1, t−4, and t−19 (1/5/20-session HAR-style memory); all predictors are known by the close of t.
- Augmented: identical baseline plus log(1 + H_t), where H_t is computed only from returns through t.
- Use chronological 70% development / 30% exploratory OOS origins, with a five-session purge between development and OOS. Fit transformations and coefficients on development only.
- Primary metric: date-first QLIKE on positive target variance. Report baseline and augmented QLIKE, absolute and percentage delta (augmented minus baseline; negative is improvement).
- Uncertainty: 5,000 circular seven-date block-bootstrap replications of paired OOS date-level loss differences, deterministic seed 20261213.
- Decision: ADVANCE only if augmented QLIKE improves and the 95% block interval for augmented-minus-baseline loss is wholly below zero, with stable coefficient sign and no single date dominating. REJECT if the interval is wholly above zero or the point estimate materially worsens with a coefficient sign opposite the frozen prediction. Otherwise INCONCLUSIVE. Numerical failure or insufficient OOS dates is INCONCLUSIVE/INFEASIBLE; do not weaken coverage, purge, model or thresholds.

## Reporting and safeguards

Report exact cohort and ready-date counts, date range, coverage distribution, feature distribution, development/OOS counts, coefficients, QLIKE, block interval, residual diagnostics and category/quote/settlement representation. Include a separate implementation that independently reconstructs the primary metrics from raw pinned archive members.

Do not access the protected separate 256-contract panel or candle indices 584–730. No new MEXC/other-venue requests, workflow edits/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not promote descriptive or predictive evidence to realized strategy alpha.

## Successor

After test and independent audit, update registry, human and machine leaderboards, six-component candidate ranking, README and timestamped session report. Prepare exactly one bounded successor task and tracking issue. Preserve all prior exclusions and keep the mandatory daily empirical-test requirement.
