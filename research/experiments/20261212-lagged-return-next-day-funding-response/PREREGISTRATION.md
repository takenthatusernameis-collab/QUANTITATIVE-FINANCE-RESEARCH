# Preregistration — lagged price pressure and subsequent realized funding response

**Status: FROZEN BEFORE OUTCOME CALCULATION**  
**Frozen:** 2026-12-12 UTC, before construction of any forward funding outcome  
**Source:** MEXC acquisition run 48133793141, artifact 16212166674  
**Artifact SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Candidate screen (maximum three)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Prior-day signed return → next-day realized funding response | 2 | 2 | 2 | 2 | 2 | 1 | 11 | **SELECT** |
| Prior-day range/volatility → next-day realized funding response | 2 | 1 | 2 | 2 | 2 | 1 | 10 | Reject: adjacent volatility-family overlap and less distinct |
| Cross-sectional trading-value concentration → next-day funding response | 1 | 2 | 2 | 1 | 2 | 1 | 9 | Reject: heterogeneous amount units across quote denominations |

The selected question concerns whether prior price pressure is associated with subsequent funding transfers, not whether funding predicts prices. Funding is strictly a forward realized outcome; no funding observation is a predictor. The fixed current-catalogue survivor cohort and category/quote heterogeneity remain explicit limitations.

## Hypothesis

Across MEXC active cross-margin perpetuals, the prior completed daily signed close-to-close return contains information about the next fixed 24-hour sum of realized funding rates. The preregistered directional expectation is positive: stronger prior returns are associated with more positive subsequent funding, consistent with directional demand/positioning pressure. This is a forecast/event-study diagnostic, not trading alpha or a causal claim.

## Frozen definitions

- Universe: exact Trend Quality active cross-margin predicate applied to the pinned catalogue; retain all eligible symbols and all categories/quote denominations. Membership is not conditional on history/readiness.
- Signal time (T): UTC daily candle close boundary.
- Predictor: `close(T)/close(T-24h)-1`, using the completed daily candle ending at (T). No contemporaneous or future price data.
- Outcome: arithmetic sum of each symbol's MEXC `funding_rate` events with `T <= settle_time < T+24h`. Settlement timestamps are realized cashflow event times. Do not divide by event count, assume a universal 8-hour schedule, interpolate, or forward-fill. The sum is the actual cumulative funding-rate amount over the fixed horizon; variable event frequency is retained and separately described.
- Funding sign: positive rate means longs pay shorts; negative rate means shorts pay longs. The target is signed rate sum, not a fully marked portfolio return.
- Only predictor/outcome pairs with a complete prior daily candle and complete source funding coverage for the entire forward 24-hour interval are valid. Missing/partial coverage is invalid, retained in a scheduled-pair ledger, and never imputed.
- Daily signal dates are UTC calendar boundaries supported by the archive. A symbol's outcome events are selected strictly by timestamp in the half-open forward window.
- Date eligibility: at least 100 signal-ready symbols and >=80% valid funding-outcome coverage of signal-ready symbols. No category or quote filter.
- Chronological split: training from first eligible date through 2025-12-31; purge 2026-01-01 through 2026-01-05; exploratory OOS 2026-01-06 through 2026-12-03. No OOS fitting or tuning.
- Primary diagnostic: date-first OOS MSE comparing (a) date fixed-effect intercept-only baseline and (b) date fixed-effect plus lagged signed return. Within each date, cross-sectional demean predictor and outcome; fit one pooled slope on training dates only, then score per-date mean squared forecast errors OOS. Paired improvement = baseline MSE minus augmented MSE.
- Secondary diagnostics: date-wise Spearman rank IC, pooled within-date slope, coefficient sign, symbol/event counts, and funding settlement-count distribution.
- Uncertainty: 5,000 circular seven-date moving-block bootstrap replications of paired date-level OOS loss differences; seed 20261212. Dates are the sampling unit.
- Independent reproduction: separately rebuild pair panel from raw per-symbol gzip files with a different iteration/vectorization path, refit and reproduce all headline metrics and bootstrap interval.
- No subgroup, category, quote, alternative lag, horizon, transformed signal, alternate split, winsorization, threshold or parameter search. Do not reverse the sign after seeing outcomes.

## Interpretation and boundaries

This tests an association with realized funding transfers only. It does not show that funding was knowable before settlement, predict price returns, establish a causal mechanism, or demonstrate a profitable executable strategy. No portfolio, trading, fees/slippage simulation or capital deployment is authorized. The source catalogue is a current observation, not historical listing/delisting truth. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

Offline pinned artifact only. No new market-data requests, workflows/dispatches, future capture, paper/live trading, credentials, proxy/VPN/IP rotation, schedules or external automation changes. Do not access protected separate 256-panel indices 584–730.
