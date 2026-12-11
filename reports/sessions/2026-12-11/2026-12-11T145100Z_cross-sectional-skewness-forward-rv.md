# Session report — cross-sectional left-skewness forward-RV test

**Session:** 2026-12-11T14:51Z  
**Starting main:** `5cfb4e811ca341cd11e4379549146d3529661662`  
**Working branch:** `agent/cross-sectional-skewness-forward-rv-20261211`

## Mandatory empirical test

Executed a new MEXC OHLCV-only hypothesis after reconciling the README, task #93, experiment registry, frozen exclusion list and existing results. The candidate was cross-sectional left-skewness of volatility-standardized daily returns → next-five-session cross-sectional median realized variance, conditional on median RV20.

The exact pinned archive was downloaded from the already-existing Actions artifact 16212166674. Its SHA-256 matched `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. No exchange requests were made. Exact 1,167-symbol Trend Quality membership was rebuilt from the 1,180-row MEXC catalogue. Six quarantined rows were excluded at their exact symbol/timestamps.

## Results and independent reproduction

Primary analysis: 1,527 cross-sections; 454 training dates; 1,066 OOS dates; minimum 100 eligible symbols/date. Training skew coefficient +0.014944. Baseline QLIKE 0.28561460; augmented 0.28798016; delta +0.00236556 (+0.8282% worse). Circular seven-eligible-observation bootstrap, 5,000 draws: 95% interval [-0.00021964,+0.00512210]. Disposition: `TEST_COMPLETED_INCONCLUSIVE`.

An independent standard-library ZIP/gzip/CSV implementation reproduced sample counts, coefficient, both QLIKE scores, delta and interval to floating-point tolerance. Both analysis scripts passed Python bytecode compilation.

## Repository work

Added the frozen exploratory plan, results, primary reproduction runner, independent audit implementation, machine-readable result and audit report. Updated the experiment registry, predictive/alpha leaderboard and README. Prepared a bounded successor task requiring another genuinely distinct empirical test and independent reproduction.

PR #94 was merged to main as `7375db698c729ab906cb7ac8d505036fd126d6a7`. The primary runner's JSON newline was corrected in follow-up commit `fb946d109b59e9d318e7cbf15cc9f57840d6ea27`; the README now links successor issue #95. Issue #93 was closed as completed after verifying the merged files. Issue #95 remains open for the next empirical test.

## Limits

The study is forecast-only, exploratory and conditional on a current-catalogue survivor cohort. It does not establish historical-universe or source acceptance. No strategy P&L, execution costs or trading alpha were tested. No validated/promotable trading alpha is established.
