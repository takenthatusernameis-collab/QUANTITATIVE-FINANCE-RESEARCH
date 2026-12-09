# Task closure — MEXC OHLC range-information variance forecast

**Closed:** 2026-12-09  
**Disposition:** INCONCLUSIVE — NOT ADVANCED  
**Timebox:** LOW; two cycles or two days; start 2026-12-09T10:16:40Z; expiry 2026-12-11T10:16:40Z.

The frozen model ran on the 256-symbol pinned MEXC survivor cohort: 103,168 development and 35,584 exploratory validation asset-date observations. Indices 584–730 were not read by the analysis.

Augmented mean QLIKE was 1.124394 versus baseline 1.123994; paired improvement -0.00039963; bootstrap 95% CI [-0.00120317,+0.00024403]. Log-RMSE worsened (1.198149 vs 1.193918), pooled OOS R² was deeply negative, and finite forecasts had extreme upper tails. No promotion or tuning.

Four deterministic tests passed locally. No CI run. Shared loader and compact panel hashes were not used/rebuilt; all 256 raw candle/funding member hashes, archive/coverage/catalogue hashes, contract identities, funding metadata and cohort digest were checked. Implementation hash was not frozen pre-outcome; final committed code/test Git blob SHA-1 values are recorded in RESULTS.json. Local tests ran against a preceding draft, not the exact final GitHub bytes. See RESULTS.md.

Source and historical-universe acceptance remain NOT_ESTABLISHED. No market-data requests, workflows, paper trading, live trading, capital deployment or external automation changes occurred.

Next task: [fresh candidate discovery after OHLC](../../tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-OHLC.md).
