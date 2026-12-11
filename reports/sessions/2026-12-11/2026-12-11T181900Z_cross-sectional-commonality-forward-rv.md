# Session report — cross-sectional commonality forward-variance test

**Date:** 2026-12-11  
**Disposition:** TEST_COMPLETED_REJECT  
**Task:** issue #95 — fresh hypothesis discovery and empirical test after cross-sectional skewness  
**Frozen plan commit:** b154e62c7d1cf8f194eea2954334c9eae40007a0

## Work performed

The current main branch, README, open issues, task specification, experiment registry, leaderboards and concurrent research changes were reconciled first. The exact MEXC acquisition artifact 16212166674 was downloaded. Its SHA-256 matched the pinned digest `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC and coverage SHA passed.

A distinct candidate was frozen before its outcome calculation: rolling 20-day average pairwise return correlation as a measure of cross-sectional commonality, predicting next-five-session variance of a descriptive equal-weight MEXC perpetual return index beyond HAR-style RV1/RV7/RV28. The feature used only consecutive, positive-volume daily returns available at the decision close. No missing dates were bridged. All 1,167 Trend Quality-eligible contracts and all categories/quote denominations were retained in the catalogue; model readiness was handled separately.

## Main result

The training coefficient on standardized average correlation was -0.184475, opposite the positive hypothesis. OOS QLIKE worsened from 1.176897 (baseline) to 1.603702 (augmented), a 36.27% deterioration. The 95% seven-day block-bootstrap interval for augmented-minus-baseline QLIKE was [+0.258557,+0.644340], wholly above zero. Disposition: **TEST_COMPLETED_REJECT**.

The independent statsmodels reproduction matched both OOS QLIKE values, the paired loss difference and bootstrap interval to floating-point tolerance. Direct pairwise-correlation matrices independently validated the fast average-correlation calculation on five windows. All 2,334 eligible per-symbol candle/funding member hashes and row counts reconciled.

## Research and operating limitations

This is a forecast-only diagnostic, not trading alpha or causal evidence. The 1,167-symbol panel is a current-catalogue survivor cohort; source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Percentage returns across USDT, USDC, USD and USD1 quote denominations were combined without numeraire conversion. The equal-weight index is descriptive and date-varying. The in-session freeze is exploratory, not confirmatory. No validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, schedule/cron or external automation changes, paper/mock trading, live orders, capital deployment, credentials, proxy/VPN/IP rotation, access-control workaround or protected 256-panel candle-index access occurred.

## Successor

Issue #96 contains the next bounded task: fresh distinct MEXC candidate discovery and an immediate empirical test using the already pinned archive. It prohibits reopening the commonality result and all earlier frozen hypotheses. The task requires a pre-outcome design freeze, independent reproduction, separate predictive and strategy-alpha leaderboards, and explicit source/universe caveats.
