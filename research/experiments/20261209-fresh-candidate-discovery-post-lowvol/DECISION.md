# Fresh candidate-discovery decision — 2026-12-09 post-low-volatility

**Task:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-10-POST-LOWVOL`  
**Starting main HEAD:** `b3b09f9aec845dc1df66022c9e6e722ce5fb8e69`  
**Disposition:** one bounded predictive replication task prepared; no outcomes calculated  
**Research status:** candidate only; not an admitted strategy

## 1. Reconciliation and protected evidence

Re-read the current README, institutional long/short and pair policies, the post-low-volatility discovery task, low-volatility closure, and the earlier pair, reversal, 50-day momentum, MAX, same-weekday, salience, Amihud, volatility-compression, breadth, dispersion and downside-shock results.

The 50-day momentum task referenced by the previous handoff is already completed and rejected after the full close/re-open turnover correction. The README is authoritative and supersedes that stale handoff. The current task is candidate discovery after the low-volatility replication.

The only eligible data source for this discovery is the already pinned offline MEXC panel:
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`

Common coverage is 731 daily bars from 2024-12-07 through 2026-12-07. The final 147 bars (indices 584–730) remain excluded from candidate selection and outcome analysis. The 256 symbols are a current-catalogue survivor cohort, not an accepted point-in-time historical universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`. No new MEXC or alternate-venue requests were made.

## 2. Comparative shortlist

### A — Leave-one-out cross-asset volatility spillover forecasting

**Mechanism:** a broad shock in peer-asset volatility may transmit to an individual contract's subsequent realized variance. This is distinct from sorting assets by their own trailing volatility (the completed low-volatility premium replication), volatility compression, downside-shock asymmetry, and cross-sectional return dispersion. It is a forecast-increment question, not a proposed trading strategy.

**Frozen candidate question:** does the trailing seven-day equal-weight mean of squared daily returns across the other 255 cohort members improve the next-seven-day realized-variance forecast for asset i, beyond a simple own-history HAR-style baseline?

**Closest literature:** Korkusuz and Sahiner (2025), *Coin impact on cross-crypto realized volatility and dynamic cryptocurrency volatility connectedness*, Financial Innovation 11, 129, reports that lagged realized volatility of large-cap coins improves forecasts for mid-cap coins, particularly XRP, and identifies volatility transmitters/receivers. The study uses high-frequency 5-minute data and four major cryptocurrencies; it does not establish that the effect transfers to this daily MEXC survivor cohort. https://doi.org/10.1186/s40854-025-00881-x

Mensi et al. (2024), *Spillovers and multiscale relationships among cryptocurrencies: A portfolio implication using high frequency data*, Economic Analysis and Policy 82, 449–479, documents dynamic spillovers and time-scale-dependent co-movement using hourly and daily data. https://doi.org/10.1016/j.eap.2024.03.021

Smales (2021), *Volatility Spillovers among Cryptocurrencies*, Journal of Risk and Financial Management 14(10), 493, reports time-varying conditional correlations and return/volatility spillovers across crypto categories. https://doi.org/10.3390/jrfm14100493

**Feasibility:** PASS for a narrowly scoped exploratory predictive replication. Daily closes permit squared close-to-close returns; the panel has 256 synchronized cohort members and 731 bars. The peer feature is leave-one-out to prevent self-inclusion. A fixed HAR-style own-history baseline and a single added peer-volatility term can be compared without external features, asset labels, or new acquisition. The data are daily squared-return proxies, not intraday realized variance; the task must use that precise terminology.

**Limitations:** no historical universe acceptance; survivor bias; only ~2 years; high cross-asset dependence; overlapping seven-day targets; daily data cannot identify intraday transmission or causal contagion. The result can establish incremental predictive association only, not causal spillover or tradable alpha.

**Decision:** SELECT one bounded replication task, with no model outcome calculated during discovery.

### B — Pairwise correlation-network centrality predicting subsequent returns

**Mechanism:** assets that become connected to many peers may experience different subsequent risk/return.

**Closest literature:** the above connectedness studies and Osmer, Tian and Zheng (2026), *Predicting Crypto Contagion: Machine Learning Forecasts of Return Spillovers*, SSRN working paper, posted 7 October 2026: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7578304

**Why not selected:** this is close to the already completed all-pairs and cross-sectional-dispersion work, requires a more arbitrary network threshold/centrality definition, and would create substantial multiple-testing and interpretation risk with only 256 survivor contracts and a short daily panel. Re-entry requires a specific, preregistered economic network definition and evidence that it adds information beyond the simple leave-one-out volatility feature.

### C — Daily co-movement similarity predicting future portfolio diversification

**Mechanism:** lagged return co-movement may predict subsequent diversification risk.

**Closest literature:** *Cryptocurrency price-based comovement* (2025), DOI 10.1016/j.iref.2025.104635, studies price similarity and future return comovement across a very large pair-month panel.

**Why not selected:** it overlaps the prior all-pairs and pair-data concentration audit, is pair-heavy rather than a clean independent mechanism, and the repository already has negative pair-family evidence. A new pairwise construction is not justified without a materially different identification strategy.

## 3. Ranking and decision

| Rank | Candidate | Mechanism distinction | Pinned-data feasibility | Decision |
|---:|---|---|---|---|
| 1 | Leave-one-out peer-volatility forecasting | Distinct incremental predictor of future variance | Pass, daily proxy only | Prepare one task |
| 2 | Correlation-network centrality | Moderate; substantial pair/network overlap | Partial | Do not admit |
| 3 | Co-movement similarity | Low-to-moderate; pair-family overlap | Pass technically, weak incremental value | Do not admit |

The institutional long/short preference is not applicable as a mandate: the selected question is a forecasting diagnostic, not a portfolio-return strategy. No short leg should be manufactured.

## 4. Handoff

Prepared task: [MEXC leave-one-out volatility spillover forecast](../tasks/MEXC-LEAVE-ONE-OUT-VOL-SPILLOVER-2026-12-09.md), tracked in GitHub issue #66.

The successor must verify pinned inputs using the existing shared loader, freeze exact feature/target chronology and code/config hash before outcome calculation, use development indices 0–437 and exploratory validation 438–583, and never read indices 584–730. No MEXC requests, new workflow, future-data capture, paper trading, live trading, or external automation changes.

No candidate is promoted. The source and historical-universe statuses remain `NOT_ESTABLISHED`.
