# Pre-outcome preregistration — MEXC index-origin breadth and trailing RV30

**Experiment ID:** 20261213-index-origin-breadth-rv30
**Parent:** issue #123
**Frozen:** 2026-12-13T20:44:00Z (before loading close values or calculating RV outcomes)
**Source:** run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`
**Claim class:** current-snapshot cross-sectional descriptive calibration; not historical prediction, causal evidence or trading alpha.

## Candidate screen (0–2 each; total 0–12)

| Candidate | Plausibility | Distinctness | Point-in-time validity | All-category breadth | Chronological feasibility | Materiality | Total | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Number of distinct MEXC `indexOrigin` reference venues → trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | **10** | Selected: plausible reference-price redundancy / arbitrage-anchor mechanism; static current metadata means descriptive only |
| Number of MEXC `conceptPlate` themes → trailing RV30 | 1 | 1 | 1 | 1 | 2 | 0 | 6 | Not selected: taxonomy breadth is not a sufficiently direct economic mechanism and overlaps prior metadata/category calibration |
| Current risk-limit mode / tier structure → trailing RV30 | 1 | 0 | 1 | 2 | 2 | 1 | 7 | Excluded before outcomes: overlaps prohibited margin/leverage calibration family |

Scores are ordinal research-priority judgments, not probabilities. No selected-outcome values were inspected during screening.

## Pre-outcome design feasibility

- Exact active cross-margin cohort predicate: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol.
- Full cohort: 1,167; retain all categories and quote/settlement denominations.
- Frozen complete window: 31 consecutive UTC daily closes from 2026-11-07 through 2026-12-07 inclusive, yielding 30 close-to-close log returns.
- Design-only coverage: 1,100/1,167 meet the exact 31-bar window. Preserve the other 67 in cohort accounting with reason-coded warm-up/gap/source status.
- Among the 1,100 window-ready contracts, raw `typeLabel × quoteCoin` strata with at least five observations and nonconstant index-origin breadth contain 1,087 observations. Thirteen remain in cohort/window accounting but cannot identify a within-stratum slope and are excluded from the estimable regression only.
- Estimable strata: (0,USD)=10; (0,USD1)=15; (0,USDC)=36; (0,USDT)=687; (2,USDT)=339. Other observed strata are retained but are too small or feature-constant for the frozen conditional estimate.
- Feature is the count of distinct strings in current-snapshot `indexOrigin`; non-missing for all 1,167. In the 1,100 window-ready cohort, counts are 1:39, 3:252, 4:209, 5:282, 6:206, 7:105, 8:7.
- Design matrix (intercept + typeLabel and quoteCoin fixed effects + origin count) has rank 6 on n=1,087; maximum hat leverage 0.10084; median 0.00329. No rank failure is apparent after the predeclared small-stratum rule.
- Outcome-independent approximate partial-correlation MDE (two-sided alpha .05, 80% power): 0.086 under independent rows; with conservative design effect 5, n_eff≈217 and MDE≈0.190 (partial R²≈3.5%). This is a planning approximation, not an outcome-derived power claim. Cross-contract dependence may be stronger; report HC3 and within-stratum permutation as sensitivity, and do not overstate inference.

## Frozen hypothesis and variables

**Directional prediction:** conditional on raw MEXC product-type label and quote denomination, contracts with more distinct index-origin reference venues have lower trailing realized variance, consistent with more diversified reference-price inputs and arbitrage anchors.

- Predictor: `index_origin_count = len(set(indexOrigin))`; no post-outcome transform or threshold selection.
- Outcome: log of the mean of squared 30 close-to-close log returns from the exact frozen window.
- Baseline: intercept + categorical raw `typeLabel` + categorical `quoteCoin`.
- Augmented: baseline + linear `index_origin_count`.
- Primary estimate: OLS coefficient with HC3 standard error and two-sided 95% confidence interval.
- Secondary robustness: 5,000 within-`typeLabel × quoteCoin` permutations of the residualized feature, seed 20261213; permute only strata with n≥5 and nonconstant feature. Report omitted small strata and do not imply this is a full-universe conditional null.
- Report n, excluded-but-retained cohort counts, category/quote/settlement coverage, coefficient, HC3 interval, p-value, adjusted R² change, influence/leverage diagnostics, Spearman correlation, and permutation p-value.

## Decision rule

- **ADVANCE (descriptive calibration only):** coefficient is negative, HC3 95% interval wholly below zero, permutation p≤0.05, and influence diagnostics show no small set dominates.
- **REJECT:** coefficient's 95% interval is wholly above zero, or the point estimate materially opposes the frozen direction with adequate precision.
- **INCONCLUSIVE:** all other cases, including non-estimable uncertainty or contradictory diagnostics.

No alternate windows, transformations, controls, subgroup searches or thresholds after outcome inspection. Any materially changed question requires a new experiment identity.

## Limitations and boundaries

`indexOrigin` is a current 2026-12-08 catalogue snapshot; historical changes to index-source composition are unavailable. The observed association cannot establish temporal prediction, causal price-discovery benefits, actual external venue data quality, or executable trading alpha. The current catalogue endpoint does not prove complete historical MEXC universe membership. Keep source and historical-universe acceptance **NOT_ESTABLISHED**.

No new market-data requests, workflows/dispatches, future capture, trading/capital actions, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not access protected separate 256-panel candle indices 584–730. Preserve the exact pinned archive SHA-256 and all 1,167 cohort members. No interpolation, gap bridging, row repair or outcome-based member selection.
