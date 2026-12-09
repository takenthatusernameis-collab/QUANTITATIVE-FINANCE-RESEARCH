# Fresh candidate-discovery decision — 2026-12-09

**Task:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-10` (successor to issue #63)  
**Disposition:** COMPLETED — one bounded offline replication prepared; no strategy outcomes calculated  
**Starting `main` HEAD:** `8134e70328794158ceef7df61bfe80ba13bb29eb`

## 1. Reconciliation and evidence boundary

Reconciled the current README and exact `main` HEAD, the institutional long/short and pair-construction policies, the December 9 discovery report, and the available prior experiment records for CLV close pressure, cohort breadth, cross-sectional dispersion, downside-shock asymmetry and volatility compression. The README and issue history also identify prior rejected or inconclusive work in pairs, daily reversal, momentum, MAX, salience and Amihud; none is reopened.

Issue #62 is closed with an owner-authored completion note stating that the same-weekday seasonality replication was **REJECTED for its fixed 256-contract cohort** and must not be tuned or reopened. However, at this reconciliation the corresponding implementation/results files were not present in the fetched `main` tree. Accordingly, this discovery relies only on the issue's disposition, not on unverified numerical performance claims. The missing canonical result publication is a documentation/evidence-persistence gap to resolve independently; it is not permission to rerun the rejected strategy.

The pinned research boundary remains the 256-symbol current-catalogue MEXC USDT-perpetual survivor cohort and 731 daily bars from 2024-12-07 through 2026-12-07. Known panel hashes:
- Candle panel: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`

No outcome bars were read, no strategy outcomes were calculated, no MEXC request was made, and no final-147-bar data was accessed. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## 2. Comparative shortlist

### A — Cross-sectional low-volatility premium with perpetual funding decomposition

**Mechanism:** a low-risk / volatility-risk premium: contracts with lower trailing realized volatility may earn different subsequent returns from high-volatility contracts. In perpetual futures, realized funding can materially change the apparent spot/price-only factor return, particularly on the short leg. This is a risk-characteristic factor, not volatility compression as a forward-volatility forecast and not a trend signal.

**Relevant literature and counter-evidence:**
- Kaya and Mostowfi (2022), *Low-volatility strategies for highly liquid cryptocurrencies*, report significant excess returns for volatility-selected low-volatility portfolios in a 2017–2021 sample: https://doi.org/10.1016/j.frl.2021.102422 .
- Pyo and Jang (2026), *Revisiting the low-volatility anomaly in cryptocurrency markets*, report a post-2017 low-volatility premium using volatility-sorted portfolios: https://ideas.repec.org/a/eee/finlet/v97y2026ics1544612326003818.html .
- Liu (2026 working paper), *What Funding Does to Crypto Factor Returns: Evidence from Perpetual Futures*, reports that funding costs erode a low-volatility strategy on Binance perpetuals and can make its premium insignificant under a one-times isolated-margin assumption: https://ssrn.com/abstract=7736138 .
- Chi et al. (2023), *An empirical investigation on risk factors in cryptocurrency futures*, report that volatility-factor premia depend on holding horizon and are not uniformly significant: https://doi.org/10.1002/fut.22425 .
- Fieberg, Liedtke and Zaremba (2024), *Cryptocurrency anomalies and economic constraints*, emphasize that costs, asset size and tradeability can materially alter anomaly profitability: https://doi.org/10.1016/j.irfa.2024.103218 .

**Pinned-data feasibility:** PASS for a narrowly scoped exploratory replication. The existing offline daily OHLC panel supports trailing realized volatility; the existing funding-event panel supports realized funding cash-flow decomposition under strict settlement-boundary rules. Fees and slippage remain assumptions, not observed fills. No new data request is required.

**Why distinct:** prior volatility-compression work asks whether a range-compression statistic forecasts forward realized volatility. This candidate asks whether a cross-sectional risk characteristic earns a subsequent return premium. The feature, target and economic claim are different. The result must not be described as a volatility forecast.

**Decision:** SELECT one fixed 30-day low-volatility long/short replication with funding separated from price returns. This is a literature replication, not a novelty claim or strategy admission.

### B — Cross-sectional return-correlation / network connectedness and forward market risk

**Mechanism:** higher synchronization or network centrality may signal weaker diversification and elevated subsequent aggregate risk.

**Literature:** Koutmos (2018) documents crypto return/volatility spillovers and time-varying contagion: https://doi.org/10.1016/j.econlet.2018.10.004 . A 2025 systematic review covers crypto connectedness and contagion: https://doi.org/10.1007/s42521-025-00155-2 . A 2026 paper studies time-varying network structure and volatility prediction using five-minute data: https://ideas.repec.org/a/eee/finlet/v87y2026ics1544612325022779.html .

**Why not selected:** it overlaps the repository's existing cross-sectional dispersion, cohort breadth and forward-RV diagnostics; daily sampling is also coarser than much of the network literature. It may be revisited only with a sharper incremental question that does not repackage existing aggregate-risk features.

### C — Funding persistence conditioned on volatility

**Mechanism:** persistent funding extremes may reflect constrained arbitrage capacity, with high realized volatility slowing convergence.

**Literature:** recent work directly studies funding persistence, arbitrage capacity and volatility-conditioned correction speed, including https://ssrn.com/abstract=7529458 and https://ssrn.com/abstract=6185958 .

**Why not selected:** the repository already contains funding-carry persistence and funding-related factor studies, while these newer papers make the proposed interaction less novel. Daily OHLC plus settlement events also cannot reproduce intraday funding pre-settlement dynamics. Do not select a cosmetic re-expression of the existing carry hypothesis.

## 3. Ranking and decision

| Rank | Candidate | Mechanism distinctness | Pinned-data feasibility | Decision |
|---:|---|---|---|---|
| 1 | Low-volatility premium with funding decomposition | High versus prior volatility-forecast diagnostics | Pass, with short survivor-cohort history and funding/cost limitations | Prepare one replication |
| 2 | Correlation/network connectedness and forward market risk | Moderate; overlaps existing breadth/dispersion work | Daily panel supports only a coarse proxy | Do not admit |
| 3 | Funding persistence × volatility-conditioned correction | Moderate; overlaps prior carry/funding work and recent literature | Intraday identification unavailable | Do not admit |

The institutional long/short preference is only a tie-breaker. Candidate A is selected because it has a specific published cross-sectional risk-premium mechanism and both price and funding fields are already present, not because a long/short structure is mandatory.

## 4. Handoff

Prepared task: [MEXC low-volatility premium replication](../tasks/MEXC-LOW-VOLATILITY-PREMIUM-2026-12-10.md).

The next agent must reconcile current `main`, verify the pinned input hashes and cohort, freeze the MEDIUM timebox before outcome calculation, then execute only the specified 30-day volatility sort. Use the first 438 bars for development and the next 146 bars as exploratory chronological validation; do not read or use the final 147 bars. Include realized funding only for settlements strictly inside open-position intervals, separate price/funding/cost attribution, charge full entry/rebalance/exit turnover, and compare with the 1x equal-weight cohort. No parameter grid, subgroup search, sign reversal, new data requests, new workflows, prospective trading or external automation changes.

No candidate is promoted. The next task is a bounded historical research replication only.
