# Pre-outcome freeze — daily high-low range variance and five-session forward RV

Freeze timestamp: 2026-12-13 UTC. This local plan was written before model outcome calculation; the GitHub commit is later than the calculation, so the result is exploratory, not confirmatory.

The daily high-low range contains information about within-session price variation omitted by close-to-close squared returns. The Parkinson range-variance proxy at origin t should have a positive coefficient and improve prediction of the next five consecutive daily close-to-close squared returns beyond own-history HAR-RV controls. Forecast-only; not causal evidence, intraday realized variance, or trading alpha.

Source: MEXC Futures run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. ZIP CRC, raw catalogue, coverage rows and all eligible candle-member hashes verified. Exact active cross-margin predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, nonempty symbol. Retain all 1,167 members and all categories, quote and settlement denominations. Membership is separate from readiness. No repair, interpolation, forward-fill or gap bridging.

Valid positive OHLC, finite OHLCV, high >= max(open,close,low), low <= min(open,close), nonnegative volume/amount, unique timestamp/date. Exact consecutive UTC daily bars required for rolling features and all five target returns.

At origin t, r_t=log(C_t/C_{t-1}). Baseline predictors: log RV1, log RV5 and log RV22. Sole added predictor: log Parkinson variance = log((log(H_t/L_t)^2)/(4 log 2)). Target: sum of squared close-to-close log returns for t+1 through t+5. Training origins end no later than 2023-12-26. OOS begins 2024-01-01. Purge overlapping targets. Per-symbol OLS on log target; lognormal smearing estimated on training residuals only. Minimum 100 training and 20 OOS origins per symbol; do not relax.

Primary metric: date-first mean QLIKE = log(forecast/actual) + actual/forecast - 1 on identical symbol-date predictions. Negative augmented-minus-baseline is improvement. 5,000 circular seven-date block-bootstrap replications, seed 20261213.

Advance forecast-only only if QLIKE improves at least 0.5%, paired interval wholly below zero, and median range coefficient positive. Reject if interval wholly above zero or median coefficient non-positive with no QLIKE improvement. Otherwise inconclusive.

Do not reopen any registry mechanism or cosmetic variant, including tick granularity, maintenance margin, max leverage, HAR/volatility memory, wick imbalance, path efficiency, signed shocks, turnover surprise, volume pressure, open gap, drawdown, contract age, return diffusion, HHI, downside breadth, skewness, entropy, weekend effects, volatility-of-volatility or pair/market correlation. The separate 256-contract panel's protected candle indices 584–730 must not be accessed. No new MEXC requests, workflow dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED.
