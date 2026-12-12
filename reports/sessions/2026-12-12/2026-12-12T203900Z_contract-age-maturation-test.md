# Session report — contract age / maturation test

The latest README and issue #109 were reconciled. The pinned GitHub Actions artifact 16212166674 was downloaded and its SHA-256 matched the task's exact expected hash. The current task's exclusion list was respected. A distinct market-maturation hypothesis using official MEXC openingTime and daily OHLCV was frozen and tested. 303 of 1,167 active cross-margin contracts met the model-specific 300-bar/opening-time readiness rule; the complete 1,167 universe was retained in the coverage accounting.

Baseline OOS demeaned-log-RV MSE 1.6147584933; augmented 1.6144245369 (0.02068% reduction). The log-age coefficient was +0.0436287, opposite the preregistered negative prediction. Date-first paired loss delta −0.0003339564; 95% circular seven-date bootstrap interval [−0.00176091,+0.00106326], crossing zero. Independent NumPy-only reconstruction matched regression coefficients and both MSE values to floating-point precision. Disposition TEST_COMPLETED_INCONCLUSIVE.

No MEXC requests, workflow dispatches, future capture, trading, credentials or schedule changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. The terminal streaming interface rejected the requested long-running small-increment wait, so a six-minute terminal wait is not claimed.
