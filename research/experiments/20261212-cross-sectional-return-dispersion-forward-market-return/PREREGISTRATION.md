# Pre-outcome freeze — cross-sectional return dispersion → five-session aggregate return

**Freeze time:** 2026-12-12 UTC, after the separate dispersion→market-RV candidate failed its frozen training-coverage gate and before any forward-return outcome, coefficient or OOS metric was calculated.  
**Source:** MEXC run 48133793141, artifact 16212166674, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Why this is a distinct fallback

The first frozen dispersion→market-RV candidate required at least 500 signal-ready contracts per date and produced no eligible training dates; it is classified INFEASIBLE without lowering that threshold or inspecting its model outcome. This fallback asks a different economic question: whether cross-sectional dispersion proxies disagreement/overpricing and predicts the sign of subsequent aggregate returns, not future volatility. The minimum breadth is separately fixed at 100 because it is a distinct return-forecast design with a single date-level target, not a relabelled volatility model.

Shortlist (0–2 each, maximum three):

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Cross-sectional return variance → next-five-session equal-weighted cohort return | 2 | 2 | 2 | 2 | 2 | 1 | 11 | **Selected** |
| Own-instrument lag-one autocorrelation → next-day return | 2 | 1 | 2 | 2 | 2 | 1 | 10 | Not selected; adjacent to prior momentum/reversal tests |
| Cross-sectional volume dispersion → next-five-session cohort return | 2 | 1 | 2 | 2 | 2 | 1 | 9 | Not selected; overlaps volume-concentration/turnover mechanisms |

Literature: Danling Jiang (2013), *The Second Moment Matters! Cross-Sectional Dispersion of Firm Valuations and Expected Stock Returns*, Journal of Banking & Finance 37(10), https://doi.org/10.1016/j.jbankfin.2013.06.017; Connolly & Stivers (2005), *Information Content and Other Characteristics of the Daily Cross-Sectional Dispersion in Stock Returns*, https://doi.org/10.1016/j.jempfin.2005.02.001; Verousis & Voukelatos (2018), *Cross-Sectional Dispersion and Expected Returns*, https://doi.org/10.1080/14697688.2017.1414515. These equity results motivate a test only; no transferability to MEXC is assumed.

## Frozen hypothesis and design

**Directional prediction:** Higher same-day cross-sectional variance of returns predicts a lower next-five-session equal-weighted mean log return of the observed active MEXC cross-margin perpetual cohort, after controlling for the cohort's trailing market return.

- **Universe:** Exact pinned predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, non-empty unique symbol; expected 1,167. No category/quote/settlement/history/familiarity membership filter.
- **Readiness:** 21 consecutive valid daily closes through t. Target-complete additionally requires five consecutive valid daily return intervals t+1..t+5. No gap bridging, interpolation or forward-fill.
- **Minimum date coverage:** At least 100 signal-ready contracts and at least 80% target-complete among signal-ready. Retain every contract in the universe ledger; report category/quote composition and unavailable counts.
- **Feature:** Sample cross-sectional variance of close-to-close log returns ending t across all signal-ready contracts, all categories and quote denominations.
- **Target:** Equal-weighted mean across the date's target-complete contracts of each contract's sum of log returns t+1..t+5.
- **Baseline predictor:** Mean of the preceding 20 completed daily equal-weighted cohort returns, computed from the same frozen eligibility/readiness rule. Require 20 consecutive preceding dates with at least 100 signal-ready contracts; otherwise omit date.
- **Augmented model:** Training-only OLS with intercept, baseline predictor and cross-sectional variance. No transformations, interactions, group fixed effects, tuning, alternate estimators or parameter sweeps.
- **Chronology:** Train decision dates through 2023-12-26; purge 2023-12-27..2023-12-31; exploratory OOS 2024-01-01 through the last fully target-complete date no later than 2026-12-03.
- **Primary metric:** Date-first mean squared forecast error. Paired improvement = baseline MSE minus augmented MSE.
- **Uncertainty:** 5,000 circular seven-date moving-block bootstrap replications of paired date-level losses; seed 20261212.
- **Decision:** Advance only if the dispersion coefficient is negative, mean paired MSE improvement is positive and its 95% bootstrap interval lies wholly above zero. Reject if coefficient is nonnegative or the interval lies wholly below zero. Otherwise inconclusive.
- **Independent reproduction:** Rebuild panel by a materially different calculation path and independently refit/score/bootstrap; report exact date/count agreement and numeric tolerances.

## Limits and prohibitions

This is forecast-only, not a portfolio or executable long/short strategy, causal claim or validated/promotable trading alpha. The cohort is current-catalogue survivor-conditioned; historical membership, source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Daily bars may have category/session heterogeneity; report all categories and quote currencies without silently dropping them. Funding is not used.

Offline pinned data only. No new MEXC/other-venue requests, workflows/dispatches, future capture, trading, capital deployment, credentials, proxy/VPN/IP rotation, schedule/cron or external automation changes. Do not access protected separate 256-panel indices 584–730.
