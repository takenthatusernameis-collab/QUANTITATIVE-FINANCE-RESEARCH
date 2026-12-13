# Session report — 2026-12-13: Parkinson range forecast

Completed pending issue #114 after the required terminal wait (>6 minutes in successive 15-second increments). Reconciled README/main and the exact successor task. Downloaded existing MEXC Actions artifact 16212166674; SHA-256 matched and ZIP CRC passed.

The exact active cross-margin predicate retained 1,167/1,180 catalogue instruments. All 1,167 eligible candle-member hashes reconciled with coverage.csv. All categories/quotes/settlement denominations were retained. Six malformed source-quarantined rows were not repaired; no missing dates were bridged. 64 instruments failed model history/readiness and two had zero candle rows; membership was preserved.

Compared per-symbol HAR-RV (log RV1/5/22) with the same model plus log Parkinson daily range variance. Training ended 2023-12-26; OOS began 2024-01-01. Readiness required >=100 training and >=20 OOS rows. Results: 160 ready instruments, 105,491 train rows, 170,196 OOS predictions over 1,068 dates. Date-first QLIKE improved 0.6688209415 -> 0.6543458019 (delta -0.0144751397; -2.1643%). 95% circular seven-date block interval [-0.0201295165,-0.0086058407]. Median range coefficient +0.2227445; 98.125% positive. Disposition TEST_COMPLETED_ADVANCE, forecast-only.

A separate standard-library CSV/gzip + NumPy implementation independently reproduced results to floating-point precision. This is not intraday realized variance, causal evidence, strategy return or trading alpha. The local pre-outcome freeze was committed after calculation; result is exploratory, not confirmatory. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha established.

No new MEXC requests, workflow dispatches, future capture, trading, credentials, schedule/cron or external automation changes occurred. Successor task requires fresh hypothesis discovery, a GitHub pre-outcome freeze, empirical test and independent reproduction.
