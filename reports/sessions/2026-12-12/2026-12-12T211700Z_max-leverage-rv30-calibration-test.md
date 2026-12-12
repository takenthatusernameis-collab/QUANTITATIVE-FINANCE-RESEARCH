# Session report — 2026-12-12: MEXC leverage-risk calibration and successor handoff

## Assignment reconciliation

The current active research assignment was issue #111. The exact MEXC archive was downloaded through the authorized GitHub Actions artifact connector, then SHA-256 and ZIP CRC verified. All 1,180 candle gzip-member hashes matched the corresponding coverage manifest entries. No MEXC request or workflow dispatch occurred.

## Candidate screen and freeze

The first typeLabel-specific HAR-RV candidate was infeasible under its frozen group-readiness rule: 160 eligible symbols were all raw typeLabel 0 and zero were raw typeLabel 2. The threshold was not relaxed. A gap-duration alternative was rejected as too close to the explicitly excluded calendar/stale-bar family. The third candidate, current MEXC maxLeverage versus trailing 30-session realized variance, was frozen in PLAN.md before outcome calculation.

## Empirical result

1,100 of 1,167 active cross-margin members had 30 consecutive daily returns ending 2026-12-07. Baseline adjusted R² was 0.21272509; augmented adjusted R² was 0.22124865. The log(maxLeverage) coefficient was -0.18018608 (HC3 SE 0.05552951; z -3.24487; p 0.00117504; 95% CI [-0.28902191,-0.07135024]). Unadjusted Spearman rho was +0.02748, p=0.36259. The frozen conditional-association rule was met: TEST_COMPLETED_ADVANCE, exploratory only.

## Independent reproduction

A separate pandas/statsmodels implementation rebuilt the sample from the original ZIP and matched sample counts, adjusted R², coefficient, HC3 standard error/p-value/interval and Spearman statistic to floating-point precision. Two primary runs produced byte-identical results JSON.

## Governance

The result, audit, machine-readable summary and two runners are committed. The human and machine leaderboard entries distinguish this descriptive cross-sectional association from predictive mechanisms and strategy alpha. Issue #111 is closed completed; issue #112 is the next bounded assignment. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

No market-data requests, workflows/dispatches, future capture, trading, credentials, schedule/cron or external automation changes occurred. The separate scheduled wake-up automation was not modified.


**Inference caveat:** HC3 handles heteroskedasticity but not cross-sectional dependence among contracts exposed to common market shocks; the nominal p-value may overstate precision. The unadjusted Spearman result is not significant. Treat the finding as an exploratory conditional association only.
