# Fresh candidate-discovery decision — 2026-12-09

**Task:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09` (issue #61)  
**Discovery disposition:** COMPLETED — one bounded replication task prepared; no outcomes calculated  
**Starting main HEAD:** `d2c0417c6221a5962647d86f72eaffa483ea7ddd`

## 1. Reconciliation and protected evidence

Reviewed the canonical README, the complete discovery task, institutional long/short policy, pair-construction policy, the daily MAX task and results, pair results/data-quality audit, daily reversal results, salience results, Amihud task/results and recent repository commit history.

The prior tasks are not reopened:
- all-pairs: no candidate passed; pair-family preference not earned;
- daily reversal and corrected 50-day momentum: rejected for the pinned cohort;
- daily MAX: inconclusive, no promotion;
- salience: inconclusive, not advanced;
- Amihud: inconclusive, not advanced.

The exact data boundary remains the pinned 256-contract MEXC USDT-perpetual current-catalogue survivor cohort, 731 daily bars from 2024-12-07 through 2026-12-07. The candle-panel hash is `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`; funding-panel hash `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`; sorted cohort digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.

No MEXC request was made. No strategy outcome was calculated. The final 147 bars were not opened or used. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## 2. Comparative shortlist

### A — Cross-sectional same-weekday seasonality

**Mechanism:** recurrent weekday-specific investor activity / attention / liquidity patterns may cause an asset's past returns on a given UTC weekday to contain information about its subsequent return performance. This is a calendar-seasonality mechanism, not a generic trailing-return rank.

**Closest replication:** Long et al. (2020), *Seasonality in the Cross-Section of Cryptocurrency Returns*, reports that average past same-weekday returns predict future cross-sectional performance across 151 cryptocurrencies; it reports the effect is not subsumed by several established characteristics. Open paper: https://nrl.northumbria.ac.uk/id/eprint/43547/1/1-s2.0-S154461232030235X-main.pdf . Bibliographic/abstract record: https://ideas.repec.org/a/eee/finlet/v35y2020ics154461232030235x.html .

**Counter-evidence:** Mueller (2024), *Revisiting seasonality in cryptocurrencies*, reports that broad return-seasonality evidence is not robust, with wide intervals for cross-sectional Monday effects: https://ideas.repec.org/a/eee/finlet/v64y2024ics1544612324004598.html . A 2025 calendar-effects study finds heterogeneous calendar anomalies among a small set of leading assets, not a broad 256-contract cross-sectional premium: https://doi.org/10.1016/j.najef.2025.102441 .

**Proposed signal:** for asset i at completed UTC daily close t, arithmetic mean of its most recent eight completed close-to-close returns observed on the same UTC weekday as t. Rank the fixed 256 symbols; long the top 51, short the bottom 51, equal dollar within legs, 1x long + 1x short. The next agent must pin exact signal/holding timing before any outcomes. Daily OHLC permits the price series; no third-party prices are needed.

**Feasibility:** PASS for a narrowly scoped exploratory replication, with an important sample limitation: only about two years of history, roughly 100 weekly repetitions per weekday overall and about 20 per weekday in the 146-bar chronological validation segment. No weekday-specific subgroup search is allowed. Daily rebalancing costs may be substantial; the task therefore requires explicit turnover/cost accounting and may conclude INCONCLUSIVE. Funding is realized P&L only at strict interior settlement events, not a predictor.

**Decision:** SELECT ONE bounded replication task. This is a literature replication, not a novelty claim. It is not admitted as a strategy or as a validated effect.

### B — Volume-surprise-conditioned return continuation

**Mechanism:** unusually high activity accompanying a directional return may distinguish information-bearing participation from low-attention price drift.

**Potential signal:** within-asset standardized log contract-volume surprise interacted with the signed daily return; portfolio rank across the same cohort.

**Closest literature context:** recurring volume periodicity is documented for BTC/ETH across centralized and decentralized venues by *Periodicity in Cryptocurrency Volatility and Liquidity* (2022), https://doi.org/10.1093/jjfinec/nbac034 .

**Why not selected:** it is too close to a volume-confirmed momentum variant after the repository's explicit momentum exclusions; the daily panel's `vol` is contract units and cannot be compared cross-sectionally without contract-size normalization and point-in-time contract-specification checks. A within-symbol standardization would reduce scale issues but would not resolve structural contract changes or the limited two-year sample. Preserve as a future idea only if a genuinely distinct mechanism and robust MEXC-native volume semantics can be demonstrated.

### C — UTC daily-boundary gap versus within-bar return

**Mechanism:** price changes across the UTC candle boundary may differ from within-candle repricing if liquidity/participant composition changes around the daily reset.

**Potential fields:** prior close, current open, current close; gap return and within-bar return can be formed from daily OHLC.

**Why not selected:** crypto trades continuously 24/7, so the UTC open/close boundary is an arbitrary aggregation cut, not a conventional overnight session. Daily candles cannot establish intraday timing or identify a causal session boundary. The signal risks being a candle-construction artifact and is not sufficiently defensible for admission without finer MEXC-native timestamps already present in the pinned data (they are not).

## 3. Ranking and decision

| Rank | Candidate | Mechanism distinctness | Pinned-data feasibility | Decision |
|---:|---|---|---|---|
| 1 | Same-weekday cross-sectional seasonality | High relative to rejected trend/lottery/pairs families | Pass, but short validation and cost-sensitive | Prepare one replication |
| 2 | Volume-surprise-conditioned continuation | Moderate; momentum overlap | Partial; contract-volume comparability unresolved | Do not admit |
| 3 | UTC-boundary gap decomposition | Moderate in theory, weak in this data resolution | Fields exist, economic identification fails | Reject for current panel |

The institutional long/short preference is only a tie-breaker. The same-weekday candidate is selected because it has a specific published cross-sectional mechanism and uses fields already present, not because a long/short structure is mandatory.

## 4. Handoff

Prepared task: [`research/tasks/MEXC-SAME-WEEKDAY-SEASONALITY-2026-12-09.md`](../../tasks/MEXC-SAME-WEEKDAY-SEASONALITY-2026-12-09.md).

The next agent must reconcile current main, verify the pinned hashes, freeze exact information/execution timing and a MEDIUM timebox before outcome calculation, then implement only the single predeclared replication. The task must treat the 146-bar validation as exploratory and low-powered, never read the final 147 bars, charge full turnover on both legs, and fail closed on missing cohort observations. No parameter grid, weekday subgroup search, sign reversal, new data requests, new workflows, prospective trading or external automation changes.

No candidate is promoted. The next task is a bounded historical research replication only.
