# Fresh MEXC candidate discovery — decision report

**Date:** 2026-12-08  
**Audited branch / starting HEAD:** `main` / `94d1cad3e865e48aa1db5d6fd380faf24ef28693`  
**Disposition:** one candidate admitted for a frozen offline historical replication; no outcome analysis performed in this discovery task.

## Scope and reconciliation

Read the current README, the institutional long/short policy, the MEXC workflow skill, current task directory, experiment directory and latest results on `main`. The current task inventory already covers: pair/cointegration, 50-day cross-sectional momentum, one-day reversal, cohort breadth, cross-sectional dispersion, downside-shock/forward volatility, volatility compression, close-location pressure, BAB, salience and Amihud illiquidity. The breadth and dispersion forecast tasks are already completed and persisted. The salience and Amihud replications are also completed and not advanced. The corrected momentum study is rejected. No candidate below reopens or tunes those studies.

The only pinned research panel available for this offline task is the 256-contract MEXC USDT-perpetual current-catalogue survivor cohort:
- candle panel: 347,594 rows; SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`;
- funding panel: 679,301 rows; SHA-256 `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`;
- source manifest SHA-256 `f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f`;
- common candles: 2024-12-07 through 2026-12-07 (731 UTC daily bars);
- common funding settlements: 2025-06-16T16:00:00Z through 2026-12-07T16:00:00Z;
- all 256 selected funding histories are marked complete/reconciled, with zero duplicate rows and finite rates in the source manifest.

This cohort is not a complete MEXC universe. Historical listing/delisting and source acceptance remain `NOT_ESTABLISHED`. The cohort's existing selection was crypto/non-stock USDT perpetuals; this is a data limitation of the pinned panel, not a new policy to restrict future research to crypto. Future candidate discovery must continue to consider every MEXC asset/product category for which the relevant native data can be verified and authorized. No new MEXC requests or workflows were made or authorized here.

## Candidate comparison

| Candidate | Mechanism and required inputs | Feasibility / novelty relative to current work | Decision |
|---|---|---|---|
| Cross-sectional funding carry persistence | Whether a contract's prior seven-day realized funding-rate sum predicts its next seven-day realized funding cashflow; long low trailing funding, short high trailing funding, with price P&L and costs separately attributed. Requires settled MEXC funding events, UTC timestamps, daily OHLC and complete per-symbol coverage. | Directly supported by the pinned funding and candle panels. Distinct from prior work, which used funding as a realized cost but did not make lagged funding the primary cross-sectional signal. Must be described as a MEXC replication, not a novel anomaly; event-time feature cut-off can avoid the unknown publication-time problem by using only settlements strictly before entry. | **SELECT** — strongest direct data fit and distinct mechanism. |
| Funding-surprise / downside-volatility fragility | Whether dispersion or fast/slow disagreement in funding predicts future downside volatility. Requires carefully lagged funding events plus future price-volatility targets. | Recent literature reports mixed, fragile results, including failure under non-overlapping weekly origins and cross-asset replication. It overlaps the completed downside-shock and forward-volatility diagnostics, and the short common funding history plus uncertain publication time make the design less clean. | Do not admit now; overlap and timing risk. |
| Re-run Amihud / liquidity-premium with alternate ranks | Liquidity-risk compensation using amount/volume and prices. | Already completed on the same cohort; validation was small, statistically imprecise and below the rebalanced cohort benchmark. Another rank/lookback/cost variant would be cosmetic tuning of a completed candidate. | Reject as duplicate; do not reopen. |

## Literature and evidence consulted

- Inan, **Predictability of Funding Rates** (SSRN, 2025; later published in *International Review of Financial Analysis*, November 2026): reports out-of-sample predictability of funding levels on major-venue contracts, while noting time-varying stability. This supports testing funding persistence, not assuming it transfers to MEXC. https://doi.org/10.1016/j.irfa.2026.105464
- Liu, **What Funding Does to Crypto Factor Returns: Evidence from Perpetual Futures** (SSRN, posted 1 Dec 2026): emphasizes decomposition of price and funding contributions and shows funding can materially change apparent factor returns. It uses Binance data and is not MEXC validation. https://ssrn.com/abstract=7736138
- Ichikawa and Nakagawa, **Funding Rate Carry Strategy for Crypto Perpetual Futures on the Hyperliquid Market** (2026): studies cross-sectional funding dispersion and separates carry from relative-price returns. It is a useful methodological reference, not a transferable performance claim. https://www.jstage.jst.go.jp/article/jsaisigtwo/2026/FIN-037/2026_168/_pdf/-char/en
- Zhivkov, **The Two-Tiered Structure of Cryptocurrency Funding Rate Markets** (2026): documents cross-venue funding-rate structure, but its multi-venue data cannot be imported into this MEXC-only test. https://doi.org/10.3390/math14020346

## Selected candidate — frozen scope for next agent

The next task is `research/tasks/MEXC-FUNDING-CARRY-PERSISTENCE-2026-12-08.md`. It is an offline, historical-only MEXC funding-persistence replication on the already pinned 256-symbol cohort. The primary evidence is the cross-sectional relationship between trailing seven-day settled funding and the next seven-day funding cashflow. A fixed equal-dollar long-low-funding / short-high-funding portfolio is a secondary economic diagnostic, with price return, funding, fees and slippage separately attributed.

The feature uses only funding settlements strictly before the next-open entry timestamp. It does not use a funding value as though it were known before settlement. It does not require or infer funding publication time. It does not use the final 147-bar segment that prior task designs reserved from outcome analysis. The task explicitly labels validation as exploratory because the panel and hypotheses have prior repository exposure.

No strategy outcomes were calculated in this discovery task. The next agent must independently verify exact current `main` HEAD, panel hashes, event coverage and no task duplication before preregistering and running the one frozen design.

## Boundaries preserved

No new MEXC requests, other-venue substitution, workflow/dispatch changes, future-data capture, paper/mock trading, live trading, capital deployment, credential changes or external ChatGPT/app schedule changes. The separate scheduled wake-up automation was not touched. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
