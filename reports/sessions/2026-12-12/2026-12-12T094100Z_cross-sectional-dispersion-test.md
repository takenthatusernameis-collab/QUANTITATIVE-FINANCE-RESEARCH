# Session report — 2026-12-12 cross-sectional dispersion test

## Preparation

Completed 37 terminal subprocess wait increments of 10 seconds each (370 seconds total) before execution. The research prompt was iteratively tightened around main-branch reconciliation, exact artifact hash verification, candidate novelty, pre-outcome freeze, all-category/quote retention, protected-index exclusion and independent reproduction.

## Previous task and repository reconciliation

The current open assignment was issue #102, not the already-closed issue #90 from an earlier handoff. Main at start was `662600060048d15e7e9a396b708d4e1ce202bd6a`. The current README required an empirical test every session and explicitly required a fresh candidate after close-location-pressure rejection.

The exact pinned MEXC artifact 16212166674 was downloaded. SHA-256 matched `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The catalogue contained 1,180 unique perpetuals and the exact Trend Quality predicate yielded 1,167 eligible contracts.

## Candidate screen

Three candidates were compared: cross-sectional return dispersion, own-instrument lag-one autocorrelation, and cross-sectional volume dispersion. Cross-sectional return dispersion was selected, motivated by Connolly & Stivers (2003), Niu et al. (2023), Fei et al. (2019), and Jiang (2013). See the two committed preregistrations.

The first frozen dispersion→forward-market-RV candidate required >=500 signal-ready contracts. The observed panel yielded only 394 dates beginning 2025-11-05 and zero training dates, so it was classified INFEASIBLE without changing its threshold or calculating outcomes.

A distinct fallback question was then frozen: whether cross-sectional dispersion predicts the next five-session equal-weighted cohort return, with a negative directional prediction and a trailing-market-return baseline. Its minimum breadth was preregistered at 100; it did not reuse the volatility target.

## Empirical result

Fallback panel: 1,507 dates, 434 training, 1,068 exploratory OOS; 101–1,115 signal-ready contracts per date; target coverage 99.8466–100%. All categories and quote denominations remained included.

Augmented dispersion coefficient was +2.53380467, contrary to the predicted negative sign. OOS date-first MSE worsened from 0.00718900 to 0.00727377 (+1.1792%). Baseline-minus-augmented improvement was -0.0000847743; 95% seven-date circular block interval [-0.00016023,-0.00001102]. Disposition: TEST_COMPLETED_REJECT.

The independent vectorized pandas reconstruction matched the primary loop implementation across all 1,507 dates (maximum target difference 1.11e-16); separate OLS and bootstrap calculations matched to floating-point precision.

## Durable changes

- Added both pre-outcome freezes and documented the first candidate's training-coverage infeasibility.
- Added result and independent-reproduction records.
- Updated registry, combined alpha/predictive leaderboard, six-component next-hypothesis priority ranking and README.
- Closed issue #102 and created issue #103 for the next distinct candidate plus mandatory empirical test.

## Integrity boundaries

No new MEXC requests, workflows, dispatches, future capture, trading, credentials, schedule/cron or external automation changes. Protected 256-panel indices 584–730 were not accessed. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established. This was a forecast diagnostic, not strategy alpha.
