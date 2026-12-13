# Session report — 2026-12-13 — Amihud illiquidity forecast

Executed canonical successor issue #122 against the current README and exact pinned offline MEXC archive. Screened three candidate mechanisms; selected the Amihud-style price-impact/illiquidity channel as distinct from turnover surprise, volume-conditioned downside pressure, order-lot feasibility and funding/fee calibration. Committed the outcome-level freeze before fitting or inspecting OOS results.

Archive SHA-256 and ZIP CRC passed. Reconstructed 1,167 active cross-margin perpetual members from the official catalogue snapshot and verified every candle member hash. 1,071 symbols had at least one complete model row; 506 had both training support and 2026 OOS scoring. Training: 326,320 rows / 506 symbols / 1,793 dates. OOS: 169,643 rows / 506 symbols / 337 dates.

The augmented model's OOS mean date-level QLIKE was 0.95740954 versus 0.95757120 baseline (0.01688% relative reduction). The illiquidity coefficient was −0.006418 (two-way symbol/date clustered 95% interval [−0.027215,+0.014379]); this contradicted the frozen positive direction but was not distinguishable from zero. The 95% seven-date block interval for augmented-minus-baseline QLIKE was [−0.00083179,+0.00061875]. Disposition: TEST_COMPLETED_INCONCLUSIVE.

A separate statsmodels implementation reopened the ZIP and reproduced the cohort, hashes, coefficient, QLIKE and bootstrap interval; maximum coefficient difference 5.56e−17. The required formal MDE estimate was not recorded pre-outcome and is disclosed as a process limitation. No market-data requests, workflows, dispatches, future captures, trading/capital actions, credentials or schedule changes occurred. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

Terminal waiting request: attempted a terminal-based 10-second-increment wait, but the terminal interface returned StreamingExecNotEnabledContainerError. No six-minute wait is claimed. Repository analysis and offline computation proceeded through the available GitHub and Python interfaces.
