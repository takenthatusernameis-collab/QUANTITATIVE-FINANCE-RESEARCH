# Session report — UTC open-gap shock → next-day RV — 2026-12-12

**Start:** 2026-12-12T00:16:33Z. **Disposition:** TEST_COMPLETED_REJECT.

The previous task issue #98 was reconciled against current main, the experiment registry, leaderboard, and frozen exclusions. The exact already-existing Actions artifact 16212166674 from run 48133793141 was downloaded once. SHA-256 matched the pinned value and ZIP CRC passed. No market-data requests or workflow dispatches occurred.

A genuinely distinct daily open/previous-close discontinuity predictor was frozen before OOS evaluation. The exact 1,167-member active cross-margin cohort and all categories/quotes were retained. No protected 256-panel indices 584–730 were accessed. The 70/30 chronological date split used development through 2025-02-26, a one-day purge, and OOS from 2025-02-28 through 2026-12-07.

Baseline date-first OOS QLIKE was -4.78240837; adding the gap feature worsened it to -4.78221808. Augmented-minus-baseline loss was +0.0001902842; the 5,000-draw circular seven-date 95% interval was [+0.0000737866,+0.0003350636]. The feature was nearly degenerate in development (14 nonzero gaps / 209,462 rows) and substantially more frequent OOS (1,037 / 392,408), a serious distribution shift. The test is rejected and must not be tuned or re-windowed.

A second NumPy least-squares implementation independently reproduced coefficients, smearing factors, QLIKE and bootstrap interval to floating-point precision. Full results and the exact source archive hash are recorded in the experiment directory.

Forecast-only evidence was added to the predictive leaderboard; the realized strategy-alpha board remains without a validated/promotable strategy. Source and historical-universe acceptance remain NOT_ESTABLISHED. No paper/mock or live trading, schedule/cron or external automation changes occurred.

Successor mandatory research discovery/test is issue #99. No validated/promotable trading alpha is established.
