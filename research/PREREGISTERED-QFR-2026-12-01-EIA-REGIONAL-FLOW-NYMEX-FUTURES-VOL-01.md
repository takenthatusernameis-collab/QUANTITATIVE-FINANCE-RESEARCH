# Preregistration — regional storage-flow dispersion and NYMEX futures volatility

Hypothesis ID: QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01
Preregistration frozen (UTC): 2026-12-01T07:40:41Z
Difficulty: MEDIUM
Difficulty rationale: The original-estimate feature archive and official NYMEX price parsers already exist, but this new feature/target pairing requires point-in-time alignment, a forecasting model, chronological purged evaluation, block-bootstrap inference and a sample-transition sensitivity. Four substantive cycles and five calendar days are sufficient; a longer tier is not justified.
Timebox start (UTC): 2026-12-01T07:40:41Z
Maximum substantive cycles: 4
Implementation deadline (UTC): 2026-12-03T07:40:41Z
Final research conclusion deadline (UTC): 2026-12-06T07:40:41Z
Expiry rule: The earlier of four substantive cycles or the final deadline governs. If source, implementation or execution remains unresolved at the applicable deadline, close as INCONCLUSIVE/INFEASIBLE. If a valid empirical run exists, apply the frozen criteria. Do not extend automatically, retune, substitute current-vintage storage values or reuse the failed ALFRED spot target.

## Research question and falsifiable hypothesis

Does cross-sectional dispersion in the first-release weekly regional natural-gas storage flow rates add out-of-sample information about the next five NYMEX futures sessions' realized variance, beyond aggregate storage flow, calendar seasonality, sample-regime effects and recent futures volatility?

Directional hypothesis: larger regional flow-rate dispersion is associated with higher subsequent futures realized variance. The incremental signal is geographic heterogeneity in the rate at which working gas changes across the five EIA regions, not the national storage announcement itself.

This is forecast-only research. It is not a causal claim, trading strategy, executable continuous contract or PnL test.

## Why this is a new identity

The prior candidate QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01 remains IDEA / NOT ADMITTED. Its DHHNGSP ALFRED Initial Release Only route failed the frozen full-panel completeness gate and is closed INCONCLUSIVE/INFEASIBLE. This preregistration does not reopen that route and does not replace missing spot prices with current-vintage values.

This hypothesis changes both feature and target:
- Feature: cross-region dispersion of week-over-week first-release stock growth rates, rather than seasonally standardized regional spot-market shocks.
- Target: EIA-published NYMEX daily futures prices transformed into a synthetic 45-calendar-day constant-maturity series, rather than the Refinitiv-sourced Henry Hub spot series.

The target is an official market-price outcome series, not a revised macroeconomic predictor. Its current historical archive is used only as a provisional outcome source; a complete historical correction log has not been established.

## Source feasibility and evidence tier

### Feature source

Use only the original EIA-912 estimates preserved in the EIA revisions/reclassifications workbook, never the current-history workbook or revised values from later reports. The completed source preflight reconstructed 544 unique, contiguous first-release rows across the five regular regions from 2015-11-13 through 2026-04-10. It found 233 of 4,520 regional numeric cells (5.1549%) differ from current history, confirming that current values cannot be substituted. Later current-history weeks without a corresponding original-estimate archive are excluded.

The five-region target sample starts 2015-12-03. The archive does not expose every sub-threshold respondent resubmission; the research uses the publicly preserved original estimates, not confidential respondent-level data.

### Target source

Use EIA's official daily NYMEX Contract 1, 2 and 3 price history to construct a 45-calendar-day-to-delivery-start constant-maturity series. The existing preflight parsed:
- Contract 1: 7,592 observations, 1994-01-13 through 2024-04-05.
- Contract 2: 7,593 observations, 1994-01-12 through 2024-04-05.
- Contract 3: 7,588 observations, 1994-01-19 through 2024-04-05.
- Derived 45-day constant maturity: 2,115 observations, 2015-11-18 through 2024-04-05, with zero missing interpolation pairs.

EIA documents a 2:30 p.m. Eastern daily close and the Contract 1 last-trading-day rule. The 45-day series is a linear interpolation between successive delivery-month contracts. It is synthetic and not directly executable. The EIA futures history ends after 2024-04-05; no extension with another vendor is permitted in this hypothesis.

### Release-calendar and structural evidence

The target-window audit found 259 complete five-session windows from WNGSR release dates 2015-12-03 through 2024-03-21, with target sessions ending 2024-03-27. It excludes 175 U.S. federal-holiday/special-schedule cases, three known special-schedule windows, the two co-released November 2023 report weeks and one incomplete futures window.

Official EIA performance evaluations state that the WNGSR followed its established weekly schedule throughout 2014-2016, 2017-2019 and 2020-2022. The 2020-2022 report's introduction says Tuesday, but its dedicated release-schedule section says Thursday; this internal inconsistency is recorded, and the dedicated section is consistent with the earlier evaluations and EIA's methodology/schedule pages. The 2023 systems-upgrade delay from November 9 to November 16 and its two-week co-release are documented and excluded. The 2018-12-05 national day of mourning is excluded. The 2024 sample-reselection transition begins after the futures target ends and is outside this sample.

The 2018 sample transition affects six otherwise eligible futures target windows (week endings 2018-07-13 through 2018-08-31). Exclude those six from primary estimation; include them only in the preregistered sensitivity with an explicit transition indicator. Include a 2018-sample regime indicator in the primary model. The 2024 transition is not in this target sample.

### Source acceptance

Feature source: VERIFIED for the public original-estimate archive and its stated coverage.

Target source: PROVISIONAL for forecast-only use. The EIA-published official NYMEX close, timestamp, contract definitions, coverage and interpolation inputs are verified, but a historical price-correction archive is not available in the preflight. The derived 45-day series is synthetic and non-executable.

Overall status: PROVISIONAL_ACCEPTED for this forecast experiment only. This does not accept the failed spot target, establish tradable prices, or authorize PnL claims.

## Frozen feature construction

For each regular weekly report ending at date t, use the original first-release regional working-gas stock estimates for the current and immediately preceding report weeks. The preceding value must be the value originally published for that preceding week, not a later revision embedded in the current report.

For each of the five regions r:

g(r,t) = (S(r,t,first) - S(r,t-1,first)) / S(r,t-1,first)

Regional flow dispersion:

D(t) = population standard deviation of the five g(r,t) values.

Aggregate flow control:

N(t) = (sum_r S(r,t,first) - sum_r S(r,t-1,first)) / sum_r S(r,t-1,first)

Fail closed on a missing region, non-positive prior regional stock, duplicate week, non-contiguous source date or non-finite value. Do not forward-fill, interpolate, use current-history values, or replace first-release values with revised values.

## Frozen target construction

For each eligible Thursday WNGSR release:
- Baseline price: prior Wednesday's 2:30 p.m. EIA-published NYMEX close.
- Five target returns: prior Wednesday close to Thursday close, then Friday, Monday, Tuesday and following Wednesday closes.
- Target: sum of the five squared daily log returns in the 45-day constant-maturity series.
- Model target: natural logarithm of realized variance.

The Thursday 2:30 p.m. close is after the standard 10:30 a.m. Eastern WNGSR release. The target ends before the next standard Thursday release. Retain the existing conservative federal-holiday, NYMEX-settlement-holiday, 2018 national-day-of-mourning and 2023 systems-upgrade exclusions. Do not invent missing closes or bridge a target window with fewer than five returns.

## Frozen model and evaluation

Observation unit: one eligible weekly WNGSR release window.

Primary sample: all complete windows except the six 2018 sample-transition windows. Compute HAR lags from all earlier complete market-volatility windows, including transition-window market returns, because those prices were observable before the forecast date. Drop the first 13 windows for HAR warm-up.

Chronological split: 60% train, 20% validation, 20% test. Purge five eligible windows at each train/validation and validation/test boundary. Fit all scaling and model parameters on training data only. No random split, shuffled cross-validation or test refit.

Baseline OLS predictors:
- log realized-variance lag 1;
- mean log realized variance over the previous 4 eligible windows;
- mean log realized variance over the previous 13 eligible windows;
- signed aggregate first-release flow rate N(t);
- absolute aggregate first-release flow rate |N(t)|;
- month-of-year fixed effects based on the Thursday WNGSR release month;
- 2018-sample regime indicator.

Augmented model: the identical baseline plus standardized regional flow dispersion D(t). Standardize continuous predictors using training-sample means and standard deviations only. Use no model selection or hyperparameter tuning.

Inference: report RMSE and MAE on validation and test; report the standardized D(t) coefficient; compute a 95% circular moving-block-bootstrap interval for the mean test squared-error reduction (baseline loss minus augmented loss), using block length 4 eligible windows and 2,000 fixed-seed replicates.

Transition sensitivity: repeat the same model with the six 2018 transition windows included and a separate transition indicator. This sensitivity cannot replace the primary result.

## Frozen decision criteria

Support requires all of the following:
1. At least 200 complete primary forecasts after source, transition, HAR warm-up and purge exclusions.
2. Positive standardized regional-dispersion coefficient.
3. Validation RMSE improvement of at least 1.0%.
4. Test RMSE improvement of at least 1.0%.
5. The 95% block-bootstrap lower bound for mean test squared-error reduction is strictly above zero.
6. Transition sensitivity retains a positive dispersion coefficient and positive test RMSE improvement.

If the valid test RMSE is worse than baseline or the dispersion coefficient is non-positive, close as REJECTED under the frozen forecasting specification. If point estimates are positive but the confidence interval crosses zero, a threshold fails, or the transition sensitivity is not supportive, close as INCONCLUSIVE under the frozen criteria. If source or execution validity fails, close as INCONCLUSIVE/INFEASIBLE. No retuning or alternate target after seeing validation/test results.

## Literature and novelty screen

Adjacent research already documents:
- storage-report announcement effects on intraday natural-gas futures volatility: Linn & Zhu (2004), https://doi.org/10.1002/FUT.10115
- asymmetric effects of storage levels, seasonal conditions and weather on natural-gas futures volatility: Ergen & Rizvanoghlu (2016), https://ideas.repec.org/a/eee/eneeco/v56y2016icp64-74.html
- seasonal and cross-sectional volatility dynamics in NYMEX natural-gas futures: Suenaga, Smith & Williams (2008), https://doi.org/10.1002/fut.20317
- regional limitations in the hedging effectiveness of a single natural-gas futures contract: Brinkmann & Rabinovitch (1995), https://doi.org/10.5547/ISSN0195-6574-EJ-Vol16-No3-5
- temperature, storage and natural-gas futures prices: https://doi.org/10.1002/fut.22402

The bounded search did not identify the exact incremental test of first-release cross-region flow-rate dispersion against five-session constant-maturity futures variance, conditional on aggregate flow, seasonality and HAR-RV. This is a preliminary novelty screen, not proof of originality. Any result must be described as incremental forecasting evidence only.

## Operational constraints

- The failed DHHNGSP ALFRED target task remains closed. Do not repeat its download, use its zeros/blanks as fills, or substitute current-vintage Henry Hub spot values.
- Use only the EIA first-release regional stock archive for predictors and the EIA NYMEX price history for the outcome.
- No paid data, secrets, live orders, capital deployment, recurring capture, new holdout or new automation.
- The target is synthetic and non-executable; no PnL, trading or strategy-ranking claim is permitted.
- Persist source hashes, target/window hashes, exact exclusions, model forecasts and result manifest. Keep raw source workbooks/HTML outside Git; commit only derived forecast rows and metadata needed to reproduce the decision.
- Daily KPI for 2026-12-01 was already satisfied by the distinct H.4.1 run 46545607461. This experiment is additional research, not quota-driven duplication.
