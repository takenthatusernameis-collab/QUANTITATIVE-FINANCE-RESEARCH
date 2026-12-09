# Candidate discovery decision — after MEXC funding source-gate closure

**Decision timestamp:** 2026-12-09 19:25:06 UTC  
**Timebox:** LOW; maximum two substantive cycles or two calendar days; discovery-only  
**Evidence boundary:** existing pinned offline 256-contract MEXC survivor panel; no outcome calculations

## Reconciliation

The current README is authoritative. The previous funding forecast was closed before outcomes because the pinned funding extract lacks per-event `collectCycle` and equivalent primary schedule evidence; observed settlement gaps cannot prove complete expected event windows. Funding remains unavailable as a predictor because publication/availability time is unknown.

The pinned panel has 256 current-catalogue survivors, daily OHLC-derived prices and funding settlement events. It does not establish historical listings/delistings, historical universe completeness, spreads, depth, trades, open interest, borrow, mark/index basis, or funding publication time. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The separate 1,180-contract acquisition is not substituted for the pinned 256-contract panel.

Frozen exclusions: no reopening or cosmetic variants of pair construction, daily reversal, 50-day momentum, daily MAX, same-weekday seasonality, low-volatility premium, leave-one-out peer-volatility, Garman–Klass range forecast, or price-pressure→future-funding.

## Comparative shortlist

| Candidate | Mechanism and literature | Existing data feasibility | Disposition |
|---|---|---|---|
| Cross-sectional return dispersion → future aggregate cohort variance | Daily dispersion may proxy cross-asset disagreement/heterogeneity and add information beyond own-history aggregate variance. Connolly & Stivers (2003, 2005); Fei et al. (2019); Niu et al. (2023). | Requires only aligned daily close returns for the already pinned 256 cohort, with strict full-cross-section coverage. Target is next-seven-day equal-weight cohort squared-return sum. Predictor is available at close t; target starts t+1. | READY, fixed-cohort predictive replication only |
| Asymmetric positive/negative dispersion → downside volatility | Literature reports asymmetric CSV components can improve volatility forecasts. Niu et al. (2023). | Daily returns permit construction, but introduces a second feature family and increases selection degrees of freedom; not necessary to establish the basic dispersion question. | CONDITIONAL; defer until a distinct preregistered follow-up, not a same-run variant |
| Cross-sectional dispersion beta → expected-return long/short factor | Dispersion risk may carry a cross-sectional premium; related literature includes dispersion-beta portfolios. | A long/short construction requires rolling beta estimation, broad stability, multiple-testing correction, robust cost/short feasibility; current OHLC-only cohort has no measured spreads/depth/fills and prior factor results are weak/inconclusive. | CONDITIONAL / not selected |

## Selection

Select only the first candidate: **MEXC cross-sectional return-dispersion volatility forecast**. This is not a strategy admission, causal claim or claim of novel economics. It is a bounded replication-inspired forecasting diagnostic with an observable predictor and target in the pinned offline data.

The key distinction from the completed peer-volatility forecast is the level and mechanism: that study used leave-one-out peer realized volatility to forecast individual-asset variance; this candidate uses contemporaneous cross-sectional return dispersion to forecast aggregate equal-weight cohort variance. The distinction is meaningful but the common volatility-prediction domain is acknowledged. The Garman–Klass study tested an individual asset's range-derived incremental variance feature; it did not test cross-sectional dispersion.

No outcomes, regressions, portfolio returns, Sharpe ratios, p-values or outcome plots were calculated during discovery.

## Literature

- Connolly & Stivers (2003), *Firm-Level Return Dispersion and the Future Volatility of Aggregate Stock Market Returns*, Journal of Financial Markets: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=142289
- Connolly & Stivers (2005), *Information Content and Other Characteristics of the Daily Cross-Sectional Dispersion in Stock Returns*, Journal of Empirical Finance, DOI 10.1016/j.jempfin.2005.02.001: https://doi.org/10.1016/j.jempfin.2005.02.001
- Fei, Liu & Wen (2019), *Cross-sectional return dispersion and volatility prediction*, Pacific-Basin Finance Journal: https://ideas.repec.org/a/eee/pacfin/v58y2019ics0927538x19301830.html
- Niu et al. (2023), *Cross-sectional return dispersion and stock market volatility: Evidence from high-frequency data*, Journal of Forecasting, DOI 10.1002/for.2959: https://doi.org/10.1002/for.2959

These papers are equity-market evidence; transfer to MEXC perpetuals is unproven. The task is a replication-inspired test, not a novelty claim.

## Handoff

Successor task: `research/tasks/MEXC-CROSS-SECTIONAL-DISPERSION-VOL-FORECAST-2026-12-09.md`, tracked in GitHub issue #71.

The successor freezes the 256-symbol cohort, 731-bar source, development origins 28–430, exploratory validation origins 438–576, final-index prohibition 584–730, one dispersion predictor, aggregate next-seven-day squared-return target, own-history baseline, pooled OLS, and seven-date block-bootstrap inference. No outcomes were calculated. Source and historical-universe acceptance remain NOT_ESTABLISHED.
