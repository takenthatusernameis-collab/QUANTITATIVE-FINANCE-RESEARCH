# Pre-outcome freeze — daily close-location × relative-volume pressure

**Frozen at:** 2026-12-12T05:57:40Z  
**Parent assignment:** issue #101  
**Source:** MEXC Futures run 48133793141, artifact 16212166674, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Claim class:** one-day-ahead return-forecast diagnostic only; not trading alpha.

## Bounded candidate screen (0–2 per component)

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological feasibility | Materiality | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Daily close-location × relative-volume pressure → next-day return | 2 | 2 | 2 | 2 | 2 | 1 | **11** |
| Volume-weighted daily return vs close return → next-day reversal | 2 | 1 | 2 | 2 | 2 | 1 | 10 |
| Daily range midpoint/close deviation → next-day return | 1 | 1 | 2 | 2 | 2 | 1 | 9 |

Select candidate 1. Candidate 2 is too close to the selected volume-price pressure proxy; candidate 3 is less distinct from already tested OHLC/range families.

## Hypothesis and frozen specification

**Mechanism:** a close near the session high (low), conditional on unusually high reported daily volume, is a coarse daily-bar proxy for directional demand/supply pressure. This is not actual trade-sign/order-flow data and must not be described as such.

For instrument i at completed daily bar t:
- `CLV_it = (2*close - high - low)/(high-low)`; if high==low, set CLV=0 and record the convention.
- `RVOL_it = log((volume_it + 1e-12)/(median(volume_i,t-20...t-1)+1e-12))`; require 20 prior consecutive daily bars.
- Signal `PRESSURE_it = CLV_it * RVOL_it`.
- Target: next consecutive daily close-to-close log return, from close(t) to close(t+1). Do not bridge missing daily timestamps.

**Baseline per instrument:** OLS with intercept, prior 5-session cumulative close-to-close log return, and log of trailing-20-session realized variance.  
**Augmented model:** baseline plus PRESSURE. Fit each instrument independently on training rows only; require at least 100 valid training observations and full predictor/target completeness. No pooled quote P&L or cross-quote aggregation.

**Chronology:** train target dates through 2023-12-31; OOS target dates 2024-01-08 through 2026-12-03. Signals use only completed bars through t; purge any row whose target falls outside its assigned split. No access to protected separate 256-panel indices 584–730.

**Primary metric:** date-first cross-sectional mean squared prediction error of next-day log returns, with each date weighted equally. Report augmented-minus-baseline MSE and percentage change. Uncertainty: circular seven-date moving-block bootstrap, 5,000 replications, fixed seed 20261212. Secondary diagnostics: date-level rank IC and per-category/quote readiness; no tuning.

**Decision:** advance only if OOS MSE improves, 95% block interval for augmented-minus-baseline loss is wholly below zero, improvement is not concentrated in a single category/quote group, and independent calculation agrees. Otherwise reject or mark inconclusive per interval. No transaction-cost or tradability claim is permitted.

## Integrity and limitations

Verify archive SHA-256 and ZIP CRC before parsing. Rebuild the 1,167 active cross-margin predicate from the raw MEXC catalogue; preserve all categories and quote denominations. Keep membership distinct from model readiness. Do not use funding as a predictor. Exclude only row-local malformed/quarantined candles; report exact counts. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The OOS period and archive have prior research exposure; this is exploratory, not pristine confirmation.

## Literature context screened before outcomes

- Fuertes, Kalotychou & Todorovic (2015), *Daily volume, intraday and overnight returns for volatility prediction: profitability or accuracy?*, Review of Quantitative Finance and Accounting, DOI 10.1007/s11156-014-0436-6. Daily volume and intraday-return information can add forecasting information, while statistical accuracy need not translate to profitability: https://openaccess.city.ac.uk/id/eprint/4967/
- Heston, Korajczyk & Sadka (2010), *Intraday Patterns in the Cross-section of Stock Returns*, Journal of Finance 65(4), DOI 10.1111/j.1540-6261.2010.01573.x. Documents periodic cross-sectional return continuation and examines volume/order-imbalance explanations; it uses intraday data unavailable here, so it motivates caution rather than direct replication: https://doi.org/10.1111/j.1540-6261.2010.01573.x

The selected signal is a deliberately crude daily OHLCV proxy; no direct order-flow inference is claimed.
