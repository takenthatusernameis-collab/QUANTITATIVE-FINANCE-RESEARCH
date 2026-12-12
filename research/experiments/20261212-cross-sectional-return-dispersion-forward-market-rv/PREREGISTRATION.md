# Pre-outcome freeze — cross-sectional return dispersion → five-session market RV

**Freeze time:** 2026-12-12 UTC, before model coefficients, OOS forecasts or OOS losses.  
**Source:** MEXC acquisition run 48133793141, artifact 16212166674.  
**Artifact SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.

## Shortlist and selection

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Cross-sectional variance of same-day returns → next-five-session market RV | 2 | 2 | 2 | 2 | 2 | 1 | 11 | **Selected** |
| Own-instrument lag-one return autocorrelation → next-day return | 2 | 1 | 2 | 2 | 2 | 1 | 10 | Not selected; adjacent to prior momentum/reversal work |
| Cross-sectional volume dispersion → next-five-session market RV | 2 | 1 | 2 | 2 | 2 | 1 | 9 | Not selected; overlaps turnover surprise and category/quote notional concentration |

Primary literature: Connolly & Stivers (2003), *Firm-Level Return Dispersion and the Future Volatility of Aggregate Stock Market Returns*, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=142289; Niu et al. (2023), https://doi.org/10.1002/for.2959; Fei, Liu & Wen (2019), https://ideas.repec.org/a/eee/pacfin/v58y2019ics0927538x19301830.html. Equity-market findings motivate but do not establish transferability to heterogeneous MEXC perpetuals.

## Frozen hypothesis and definitions

**Hypothesis:** Within the observed active MEXC cross-margin perpetual survivor cohort, larger cross-sectional dispersion of same-day close-to-close log returns contains incremental information about the next five completed daily sessions' cross-sectional mean realized variance, beyond the cohort's own trailing variance.

- **Universe:** Exact pinned catalogue predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, non-empty unique symbol. Expected 1,167 members. No category, quote, settlement, history-length or familiarity filter is applied to membership.
- **Readiness:** A member needs 21 consecutive valid daily closes through t (20 return intervals, including t). A target-complete member additionally needs five consecutive valid return intervals t+1 through t+5. Do not bridge gaps, interpolate or forward-fill. Retain the universe ledger and report unavailable members separately.
- **Minimum date coverage:** At least 500 signal-ready members and at least 80% target completeness among signal-ready members. If not met, omit the date with a reason; do not lower thresholds.
- **Feature:** Sample cross-sectional variance of member close-to-close log returns ending on t, calculated across all signal-ready members irrespective of category or quote.
- **Baseline:** Equal-weighted mean across the date's target-complete members of each member's trailing 20-session sum of squared log returns ending t, multiplied by 5/20.
- **Target:** Equal-weighted mean across the same target-complete members of each member's sum of squared log returns over t+1 through t+5.
- **Augmented model:** Training-only OLS of target on an intercept, baseline forecast and cross-sectional return variance. No transformations, interactions, group fixed effects, tuning, alternate estimators or parameter sweeps.
- **Chronology:** Training decision dates through 2023-12-26. Purge 2023-12-27 through 2023-12-31. Exploratory OOS decision dates 2024-01-01 through the last fully target-complete date no later than 2026-12-03. Do not read protected separate 256-panel indices 584–730.
- **Primary metric:** Date-first mean QLIKE, with strictly positive forecasts floored at 1e-12 only for metric definition. Paired improvement is baseline loss minus augmented loss.
- **Uncertainty:** 5,000 circular moving-block bootstrap replications of paired date-level losses, block length seven dates, seed 20261212.
- **Decision:** Advance only if the fitted dispersion coefficient is positive, mean paired QLIKE improvement is positive, and the 95% bootstrap interval for improvement lies wholly above zero. Reject only if the interval lies wholly below zero. Otherwise inconclusive. No claim of trading alpha or causality.
- **Independent reproduction:** Rebuild feature/target rows through a materially different calculation path and independently refit/score/bootstrap paired losses; report exact row/date agreement and numeric tolerances.

## Integrity and interpretation

Verify exact ZIP SHA-256, CRC, manifest, 1,180 catalogue identities, 1,167 eligibility matches, per-symbol coverage and OHLC invariants before analysis. Keep all categories and quote denominations in the analysis; report their signal/target availability contribution. Current-catalogue survivor conditioning, session heterogeneity, ragged histories and unknown historical listing/delisting remain limitations. Source and historical-universe acceptance remain **NOT_ESTABLISHED**. The acquisition does not establish historical point-in-time universe membership.

This is a forecast diagnostic, not an executable long/short strategy, portfolio return, causal claim or validated/promotable trading alpha. No funding predictor is used.

## Boundaries

Offline pinned data only. No new MEXC or other market-data requests, workflows, dispatches, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedule/cron or external automation changes. Do not access protected indices 584–730.
