# Next-agent task — MEXC leave-one-out peer-volatility spillover forecast

**Task ID:** `MEXC-LEAVE-ONE-OUT-VOL-SPILLOVER-2026-12-09`  
**Status:** COMPLETED — INCONCLUSIVE / NOT ADVANCED; no strategy admission  
**Difficulty:** MEDIUM  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from execution start, whichever expires first  
**Mode:** offline historical predictive replication; no trading strategy or portfolio P&L claim

## Research question

Does recent volatility across the other MEXC cohort contracts add incremental information about the next seven days of an individual contract's realized variance, beyond that contract's own recent variance history?

This tests a peer-volatility transmission/predictability mechanism. It is not a causal contagion test, a trading strategy, or a novelty claim.

## Literature reviewed

- Korkusuz and Sahiner (2025), *Coin impact on cross-crypto realized volatility and dynamic cryptocurrency volatility connectedness*, Financial Innovation 11, 129. The paper reports that lagged realized volatility of large-cap coins improves forecasts for mid-cap coins, especially XRP, using high-frequency data. DOI: https://doi.org/10.1186/s40854-025-00881-x
- Mensi et al. (2024), *Spillovers and multiscale relationships among cryptocurrencies: A portfolio implication using high frequency data*, Economic Analysis and Policy 82, 449–479. DOI: https://doi.org/10.1016/j.eap.2024.03.021
- Smales (2021), *Volatility Spillovers among Cryptocurrencies*, Journal of Risk and Financial Management 14(10), 493. DOI: https://doi.org/10.3390/jrfm14100493
- Osmer, Tian and Zheng (2026), *Predicting Crypto Contagion: Machine Learning Forecasts of Return Spillovers*, SSRN working paper, posted 7 October 2026: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7578304

These papers motivate a replication question but do not validate the proposed daily MEXC feature or forecast.

## Mandatory pre-outcome actions

1. Reconcile current `main`, README and task status. Read the institutional long/short policy and prior volatility, pair, dispersion, momentum, MAX and low-volatility reports.
2. Record exact UTC start, MEDIUM rationale, four-cycle maximum, hard deadline (no later than five calendar days), frozen code/config hash and decision criteria before calculating targets or comparing forecast outcomes.
3. Use only the already pinned offline inputs. Verify all of:
   - Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
   - Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
4. Use the existing shared loader; do not duplicate or weaken source validation. If the pinned raw artifact cannot be retrieved from an already authorized repository artifact path, stop and report the exact missing artifact; do not make new MEXC requests or substitute data.

## Data boundary

- Fixed cohort: all 256 pinned MEXC USDT-perpetual current-catalogue survivor symbols.
- Common daily bars: 731, 2024-12-07 through 2026-12-07 UTC.
- Development: indices 0–437 inclusive.
- Exploratory chronological validation: indices 438–583 inclusive.
- Final indices 584–730 are excluded from all candidate-selection, fitting, feature selection, target calculation, scoring and reporting code. Do not read, summarize or use them.
- No arbitrary asset filters, top-N subset, volume filter, or replacement of missing contracts.
- If any required cohort observation is missing for a forecast date, fail closed for that date; quantify the reason rather than silently dropping a symbol.
- The panel is a current-catalogue survivor cohort. Historical listing/delisting, source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
- Daily squared-return measures are proxies; do not call them intraday realized variance.

## Frozen definitions

Let (r_{i,t} = C_{i,t}/C_{i,t-1}-1), using completed daily closes only.

For each asset (i) at completed close (t):

**Own-history baseline predictors**
- (RV7_{i,t} = \sum_{k=0}^{6} r_{i,t-k}^2)
- (RV28_{i,t} = \sum_{k=0}^{27} r_{i,t-k}^2)

**Peer-volatility predictor**
- (PEER7_{i,t} = \frac{1}{255}\sum_{j\ne i}\sum_{k=0}^{6} r_{j,t-k}^2)
- Compute the leave-one-out peer term across exactly the other 255 fixed cohort members. No self-inclusion and no dynamic universe changes.

**Target**
- (FWD7_{i,t} = \sum_{k=1}^{7} r_{i,t+k}^2), the next seven completed daily close-to-close squared returns.
- The forecast is formed after close (t), and the target begins strictly after that close.
- Use only origins for which all seven future daily returns lie entirely within the allowed development or validation segment; do not let a target straddle the split boundary.
- Never compute targets or features using final indices 584–730.

## Frozen comparison

Use one simple, predeclared pooled linear forecasting comparison; no machine learning, feature search, hyperparameter search or per-asset model selection.

- Baseline: (log(FWD7_{i,t}+\epsilon)) predicted from asset fixed effects plus (log(RV7_{i,t}+\epsilon)) and (log(RV28_{i,t}+\epsilon)).
- Augmented: the same baseline plus (log(PEER7_{i,t}+\epsilon)).
- Freeze (epsilon=10^{-12}) in squared-return units.
- Fit coefficients on development observations only. Do not fit on validation or refit after inspecting validation.
- For numerical stability, standardize predictors using development-only means/standard deviations; apply those same values to validation. Record the fitted coefficients and transforms.
- Use an asset fixed-effect intercept for each of the 256 fixed symbols. Do not silently drop symbols. If the fit is rank-deficient or any asset has insufficient development observations, fail closed and report it rather than changing the model.
- Primary metric: validation mean QLIKE for positive variance forecasts, with forecasts floored at (10^{-12}). Report baseline and augmented QLIKE and the paired difference.
- Secondary diagnostics: validation log-RMSE, cross-sectional Spearman correlation between forecast and target per date (then average), and pooled out-of-sample (R^2) relative to the baseline mean forecast. These are descriptive and must not replace the primary metric.

## Chronology and leakage controls

- The target horizon is seven days; origins must be purged so no development target overlaps the validation period.
- Development origins must have all seven target returns ending no later than index 437.
- Validation origins must begin no earlier than index 438 and have all seven target returns ending no later than index 583.
- Fit transforms and coefficients only on development.
- No random train/test split, no final-147-bar access, no tuning, no rolling refit, no alternate target horizon, no subgroup tests and no sign changes.
- Record exact first and last feature/target timestamps and prove strict chronology in tests.

## Inference and interpretation

- Report paired per-asset/date loss differences and an uncertainty interval using a deterministic block bootstrap over calendar-date blocks (block length 7, 5,000 replicates, fixed seed `20261209`). Preserve the cross-section within each sampled date block.
- Report validation date count, asset-date count, per-symbol coverage, missingness and the distribution of peer volatility.
- Discuss cross-sectional dependence and the short two-year sample. Do not treat 256 correlated contracts as 256 independent time series.
- A positive result is incremental predictive association only. It does not establish causal contagion, an executable edge, capacity, or trading profitability.
- No funding predictor: funding publication availability is unknown. Do not use funding in this feature or target. It is not needed for this variance forecast.

## Decision rule

Return `ADVANCE`, `REJECT` or `INCONCLUSIVE`.

Advance to a separate, independently preregistered replication only if:
1. the augmented model lowers validation QLIKE versus the baseline;
2. the paired block-bootstrap interval for the QLIKE improvement excludes zero in the favorable direction;
3. improvement is not driven by one or a few dates/assets;
4. the validation sample and coverage pass the frozen completeness checks; and
5. results are reproducible byte-for-byte.

Otherwise reject or mark inconclusive without changing the model. Do not convert a predictive improvement into a trading-strategy claim.

## Deliverables and boundaries

- Implementation and deterministic tests under existing repository conventions.
- Preregistration with exact UTC timestamp, code/config hash and frozen model.
- Machine-readable metrics and per-date validation diagnostics.
- Concise results report and task closure.
- Byte-identical regeneration and an independent arithmetic/timing audit.
- Update README handoff and issue only after completion.

No new MEXC requests, other-venue data, final-147-bar access, new workflow/dispatch bridge, future-data capture, paper/mock trading, live orders, capital deployment, credentials or external automation changes.


## Closure — 2026-12-09

The frozen model was evaluated on the pinned 256-contract cohort. Mean validation QLIKE improved, but log-RMSE was slightly worse, pooled OOS R² versus the development-mean benchmark was negative, and the gain was dominated by TAIKO_USDT (61.4% of positive per-asset contributions). The preregistered concentration condition failed; disposition is INCONCLUSIVE — NOT ADVANCED. See `research/experiments/20261209-peer-volatility-spillover/RESULTS.md` and `RESULTS.json`. Final indices 584–730 were not accessed. The implementation hash was not captured pre-outcome; the committed replay was not executed in the repository environment during this run. Successor discovery is tracked by issue #67 and `research/tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-PEER-VOL.md`.
