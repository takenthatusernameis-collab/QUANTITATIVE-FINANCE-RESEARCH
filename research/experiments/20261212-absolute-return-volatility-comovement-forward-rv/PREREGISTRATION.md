# Pre-outcome preregistration — cross-sectional volatility co-movement → five-session forward RV

**Experiment ID:** `20261212-absolute-return-volatility-comovement-forward-rv`  
**Freeze timestamp:** `2026-12-12T09:42:39Z`  
**Starting main HEAD:** `0d8012b8dd4c936b6dc6c3f71a4b2f4f0d47e141`  
**Claim class:** exploratory forecast diagnostic only; not trading alpha or causal evidence.  
**Status:** frozen before calculating any candidate-model coefficients, forecasts, or OOS losses.

## 1. Bounded candidate screen

The screen excludes already-tested or infeasible mechanisms and cosmetic variations: momentum/reversal, pairs, BAB/low-volatility, Daily MAX, Amihud/price impact, turnover surprise, category/quote HHI, downside breadth, cross-sectional return dispersion/skewness, lagged-return diffusion, HAR-RV memory, volatility-of-volatility, tail-event recurrence, signed-shock asymmetry, return-correlation commonality, peer-volatility level spillover, OHLC/Garman–Klass/range estimators, volatility compression, close-location/volume pressure, open gaps, drawdown depth, weekend/calendar patterns and funding prediction without publication-time evidence.

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth/readiness | Chronological OOS | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Rolling 60-session leave-one-out mean pairwise correlation of peers' absolute daily returns → per-contract five-session forward RV, added to own HAR-RV | 2 | 2 | 2 | 1 | 2 | 1 | **10** | **Selected** |
| Cross-sectional dispersion of trailing per-contract RV20 levels → future aggregate risk | 2 | 1 | 2 | 1 | 2 | 1 | 9 | Not selected: closer to prior cross-sectional dispersion / activity-HHI family; weaker incremental distinction |
| Post-listing early-return drift → subsequent return | 2 | 1 | 2 | 1 | 2 | 1 | 9 | Not selected: adjacent to completed listing-age event study and rejected momentum/reversal family; opening-time coverage is incomplete |

Scores are transparent research-priority judgments, not probabilities or alpha estimates. The institutional long/short preference is not a mandate for this univariate forecasting diagnostic; no artificial long/short strategy will be constructed.

## 2. Mechanism and directional hypothesis

**Mechanism:** contracts can experience synchronized changes in the magnitude of returns even when their return signs differ. Rising cross-contract co-movement in absolute returns may indicate common volatility shocks or volatility connectedness not captured by an individual contract's own recent variance history. For each target contract, the peer feature excludes that contract from every correlation pair, avoiding mechanical self-inclusion.

**Hypothesis:** a higher rolling cross-sectional mean pairwise correlation of absolute daily returns contains positive incremental information about the next five completed daily sessions' realized variance of an individual MEXC perpetual, beyond that contract's own HAR-RV history.

This is not a replication of the already-rejected signed-return-correlation feature: the new signal is sign-insensitive and measures co-movement in return magnitudes. It is also distinct from the earlier leave-one-out peer-volatility-level feature, which averaged peers' squared-return levels rather than measuring dependence among volatility proxies.

## 3. Pinned source and universe

- MEXC Futures Actions run: `48133793141`.
- Artifact: `16212166674`.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Catalogue: 1,180 records; exact active cross-margin predicate retains 1,167 unique symbols:
  `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.
- All categories, quote denominations and settlement denominations remain in cohort membership. No crypto-only, USDT-only, familiarity, performance, volume, price, opening-time or survival filter is applied.
- No funding predictor is used. Funding timestamps in this archive are settlement event times, not demonstrated publication/availability times.
- Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.

## 4. Signal, outcome and readiness

For symbol (i), let (r_{i,t}=log(C_{i,t}/C_{i,t-1})), only when retained UTC daily bars are exactly 86,400 seconds apart. No gap bridging, forward filling, interpolation or quarantine-row repair is permitted.

At each decision close (t):

1. **Signal-ready set (S_t):** eligible symbols with exactly 60 consecutive valid close-to-close log returns ending at (t), and nonzero sample variance in their 60 absolute-return observations. A constant absolute-return series is unavailable for this correlation feature on that date; it is not removed from universe membership.
2. **Feature:** (VCOM_t), the arithmetic mean of all off-diagonal Pearson correlations between the 60-observation absolute-return series ((|r_{i,t-59}|,ldots,|r_{i,t}|)) for symbols in (S_t). Each pair uses the same 60 UTC dates. Use every eligible category and quote group. Do not select or weight assets based on future outcomes. The primary implementation may use the exact complete-panel identity for the mean off-diagonal correlation; the independent implementation must calculate the correlations directly.
3. **Target-ready set (T_t):** members of (S_t) with five consecutive valid future returns (r_{i,t+1},ldots,r_{i,t+5}). Feature construction uses (S_t), never (T_t); therefore future completeness cannot alter the predictor.
4. **Date eligibility:** require at least 100 members in (S_t), at least 100 in (T_t), and (|T_t|/|S_t|ge 80\%). Omit a date that fails and record the reason. Do not weaken these thresholds.
5. **Per-symbol target:** (RV5^{fwd}_{i,t}=\sum_{k=1}^{5}r_{i,t+k}^{2}).
6. **Own-history predictors:** (RV1_{i,t}=r_{i,t}^{2}); (RV5_{i,t}) is the mean of the last five squared consecutive returns ending at (t); (RV22_{i,t}) is the mean of the last 22 squared consecutive returns ending at (t).

Pre-outcome availability audit from the pinned archive, using the exact 60-return signal rule and without inspecting feature values or forward return magnitudes:

- 1,487 dates satisfy the cross-sectional feature/date-readiness rules.
- 414 eligible training dates, from 2022-11-08 through 2023-12-26.
- 1,068 eligible OOS dates, from 2024-01-01 through 2026-12-03.
- The 2023-12-27 through 2023-12-31 decision dates are purged.
- Signal-ready instrument count percentiles (minimum / 25th / median / 75th / maximum) on eligible dates: 100 / 160 / 245 / 481 / 1,001.
- Target-completeness percentiles (minimum / 25th / median / 75th / maximum): 99.8369% / 100% / 100% / 100% / 100%.
- 155 symbols meet the frozen model-readiness rule of at least 100 training and 20 OOS target-complete observations; pre-outcome row counts are 54,542 training and 165,540 OOS symbol-dates.

These figures describe feature/target availability only. No target magnitudes, model coefficients, forecast values, or OOS losses were inspected when selecting the candidate or freezing this plan.

## 5. Frozen model, chronology and scoring

Fit independent per-symbol OLS models on the same eligible rows:

- **Baseline:** (log(RV5^{fwd}_{i,t})=a_i+b_{1,i}log(RV1_{i,t})+b_{5,i}log(RV5_{i,t})+b_{22,i}log(RV22_{i,t})+\epsilon_{i,t}).
- **Augmented:** the same model plus (c_i,z(VCOM_t)), where the (VCOM_t) standardization uses only eligible training-date means and standard deviations and is then held fixed OOS.
- Training decision dates: 2021-01-21 through 2023-12-26 (the feature-readiness rule means the first eligible date is 2022-11-08). The last training target ends by 2023-12-31.
- Purge: decision dates 2023-12-27 through 2023-12-31.
- Exploratory OOS decisions: 2024-01-01 through 2026-12-03; each five-session target ends by 2026-12-08.
- Each symbol must have at least 100 eligible training observations and at least 20 eligible OOS observations. Keep the 1,167-member universe ledger regardless of this model-specific readiness rule.
- Fit all coefficients and Duan residual-smearing factors on training rows only. Forecasts are strictly positive; use the same fixed numerical clipping and target floor of (10^{-14}) for both models, and disclose their use.
- **Primary metric:** QLIKE (q(y,\hat y)=y/\hat y-\log(y/\hat y)-1), averaged first across model-ready symbols within each OOS date and then equally across dates. Baseline and augmented scores use identical symbol-date rows. Lower is better.
- **Uncertainty:** 5,000 circular moving-block bootstrap replications of the date-first paired difference (augmented QLIKE minus baseline QLIKE), block length seven OOS dates, seed `20261212`.
- Report training coefficient median and positive share across symbols, all date-first metrics, relative loss change, bootstrap interval, category readiness, date-level counts and full data limitations.
- **Advance:** only if the median fitted (c_i) is positive, augmented mean QLIKE is lower, and the 95% bootstrap interval for augmented-minus-baseline loss is wholly below zero.
- **Reject:** if the 95% interval is wholly above zero, or the median fitted (c_i) is non-positive and the aggregate forecast evidence does not offset that direction.
- Otherwise record **INCONCLUSIVE**. No parameter tuning, alternative windows, thresholds, transformations, estimators or subgroup searches are permitted.

## 6. Literature and scope qualification

- Kalnina, Ilze and Kokouvi Tewou (2025), “Cross-sectional dependence in idiosyncratic volatility,” *Journal of Econometrics* 249, Part B, 106003. DOI: [10.1016/j.jeconom.2025.106003](https://doi.org/10.1016/j.jeconom.2025.106003). The paper documents cross-sectional dependence in idiosyncratic volatilities and develops high-frequency bias-corrected estimators; it specifically cautions that naive dependence estimators can be biased. This experiment's 60-day daily absolute-return correlations are a simple proxy, not the paper's estimator or an estimate of residual idiosyncratic volatility.
- Korkusuz, Burak and Mehmet Sahiner (2025), “Coin impact on cross-crypto realized volatility and dynamic cryptocurrency volatility connectedness,” *Financial Innovation* 11, article 129. DOI: [10.1186/s40854-025-00881-x](https://doi.org/10.1186/s40854-025-00881-x). This study finds cross-crypto volatility connectedness and some incremental HAR forecast gains using high-frequency data for four selected cryptocurrencies; it does not establish transfer to this broader daily MEXC cohort.
- The literature motivates a falsifiable test only. It does not predetermine a positive result, establish causality or validate strategy returns.

## 7. Integrity, reproduction and prohibited actions

Verify the exact ZIP hash, ZIP CRC, acquisition manifest, 1,180 catalogue records, 1,167 eligibility matches, per-symbol coverage metadata and all eligible candle-member hashes/row counts before analysis. Reject malformed/non-finite/nonmonotonic OHLC rows and preserve all recorded gaps; do not repair or interpolate. Report the quarantined rows, leading/internal gaps and current-catalogue survivor limitations.

A separate implementation must independently rebuild the complete eligible panel, absolute-return feature, per-symbol model fits, Duan smearing, OOS QLIKE and bootstrap. It must compare exact eligible symbols/dates/rows and numeric tolerances. Deterministic synthetic tests must cover: absolute-return (not signed-return) correlations; constant-series exclusion; exact 60-day window; gap handling; predictor cutoff at (t); target (t+1ldots t+5); signal/target cohort separation; train-only standardization; and reproducibility.

No new market-data requests, workflows/dispatches/edits, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not modify the scheduled wake-up automation. Do not access protected separate 256-panel indices 584–730.

This is a forecast diagnostic only. **No validated/promotable trading alpha is established.** Source and historical-universe acceptance remain **NOT_ESTABLISHED**.


## Pre-outcome clarification — leave-one-out peer feature

**Clarified at:** `2026-12-12T09:44:00Z`, before any model coefficients, forecast values, or OOS losses were calculated.

To prevent a target contract's own absolute-return history from entering its peer signal, the feature is **leave-one-out for each target symbol**: calculate the mean pairwise absolute-return correlation among all other signal-ready symbols, excluding every pair that contains the target. The minimum `|S_t| >= 100` threshold is unchanged; every target therefore has at least 99 peers. This is an implementation-precision improvement to the feature interpretation, not a change to the selected mechanism, 60-session lookback, data, date coverage rules, target, HAR baseline, sample chronology, or decision criteria. The initial committed preregistration remains visible in Git history; no outcome or feature-value review preceded this clarification.


## Pre-outcome numerical and standardization clarification

**Clarified at:** `2026-12-12T09:46:00Z`, before any model coefficients, forecast values, or OOS losses were calculated.

- The single pooled feature standardization uses the arithmetic mean and sample standard deviation of (VCOM_{i,t}) across the complete eligible **training symbol-date rows for all symbols meeting the frozen 100-training / 20-OOS availability rule**, before any model-rank checks. This training-only mean and standard deviation are shared by all per-symbol fits and frozen OOS. A zero or non-finite standard deviation is a design failure; do not silently substitute another scale.
- Realized variance predictors are nonnegative. For the natural-log model columns only, apply the same fixed floor (max(RV,10^{-14})) before taking the natural logarithm; apply it symmetrically to baseline and augmented models. Apply the same (10^{-14}) floor to the positive-variance target in log fitting and QLIKE evaluation. This is a fixed numerical convention, not a feature search or row-specific correction.
- OOS fitted log-forecasts are clipped to ([-30,10]) before exponentiation and multiplication by the training-only Duan smearing factor. The same bound applies to both models.
- OLS uses the complete frozen design matrix and `numpy.linalg.lstsq`. Both models must be full column rank (4/4 baseline; 5/5 augmented). A rank failure is disclosed and excludes that symbol from both model comparisons; no regressor is dropped and no alternative estimator is substituted.
- The complete sample for each symbol is formed before fitting and is identical for baseline and augmented models. No outcome-dependent sample selection is allowed.
