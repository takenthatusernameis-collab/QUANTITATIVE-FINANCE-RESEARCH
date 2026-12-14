# Results — lower-tail peer beta → five-session forward downside semivariance

**Disposition: TEST_COMPLETED_REJECT (forecast-only).** The frozen augmented model materially worsened date-first out-of-sample QLIKE. The failure is dominated by severe extrapolation in a small number of per-symbol fits, especially STRK_USDC; this is a model-stability failure, not evidence of a robust cross-sectional tail-risk premium.

## Source and cohort

- MEXC run 48133793141 / artifact 16212166674.
- Exact ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP integrity PASS.
- Exact MEXC active cross-margin perpetual cohort: 1,167 of 1,180.
- All 1,167 eligible candle-member SHA-256 values matched the pinned coverage manifest; zero hash failures.
- 619,271 raw eligible candle rows; 618,076 valid adjacent-UTC-day close-to-close returns after enforcing a 86,400-second timestamp difference. Missing calendar intervals were not bridged.
- All categories, quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows were retained in cohort accounting.
- The model-ready sample was 404 symbols, all raw `typeLabel=0`; quotes: 368 USDT, 26 USDC, 10 USD. This is a material coverage limitation, not an ex-ante universe filter.

## Frozen feature and model

The feature is an asset-specific lower-tail peer beta: an OLS slope of own daily return on the leave-one-out equal-weight peer-market return, estimated only on the lowest 20% of peer-market observations in the trailing 120 UTC calendar days, with at least 96 paired observations and at least 20 tail observations. Peer returns are within-date winsorized at the 1st/99th percentiles and require at least 100 other observed contracts.

The baseline is per-symbol OLS using log downside semivariance over the trailing 1, 5 and 22 valid one-day returns. The augmented model adds the lower-tail peer beta. The target is the mean squared negative return over the next five valid one-day returns. Training decisions end 2025-12-31; OOS decisions begin 2026-01-01. No funding predictor is used because funding settleTime is not a publication/availability timestamp.

## Feasibility and coverage

| Measure | Result |
|---|---:|
| Feature rows | 468,557 |
| Symbols with any feature row | 918 |
| Model-ready symbols (≥100 training rows) | 404 |
| Training rows | 249,162 |
| Training decision dates | 1,110 |
| OOS rows | 136,148 |
| OOS dates | 337 |
| Complete seven-date OOS blocks | 48 |
| Rank-deficient baseline / augmented fits | 0 / 0 |
| Median paired observations in tail-beta window | 120 |
| Minimum paired observations | 96 |
| Median tail observations | 24 |
| Minimum tail observations | 20 |

Outcome-blind training-only precision proxy: the in-sample date-first QLIKE-difference standard deviation was 0.05701. Across 158 complete seven-date training blocks, the rough 80%-power / 5%-two-sided MDE proxy was 0.01270 QLIKE units. This is a planning approximation, not a formal power calculation.

## Primary OOS result

| Metric | Baseline downside-HAR | Downside-HAR + lower-tail peer beta |
|---|---:|---:|
| Date-first OOS QLIKE | 5.80535324 | 281,927.77703545 |

- Augmented-minus-baseline QLIKE: **+281,921.97168220** (worse).
- Relative worsening: **+4,856,241.47%**.
- 5,000-draw circular seven-date block-bootstrap 95% interval: **[+107.5904, +851,113.9201]**, wholly above zero.
- Median fitted tail-beta coefficient: **+0.009043**; positive coefficient share: **50.50%**; coefficient range: **[−34.3881, +28.6757]**.

The frozen reject rule is met: the point estimate is positive and the date-block interval is wholly above zero.

## Model-instability diagnosis

The augmented loss is extremely concentrated. STRK_USDC contributes **99.77%** of total augmented QLIKE. Its training tail-beta range ended at 1.644, while its OOS feature reached 5.077; its fitted tail-beta coefficient was −7.4795. This combination drove the minimum OOS log forecast to −32.76 (the implementation applies the frozen numerical safety bound at −30 before exponentiation). Four of 404 fitted tail-beta coefficients had absolute magnitude above 10.

A post-hoc concentration diagnostic excluding STRK_USDC still showed a positive augmented-minus-baseline QLIKE difference (+639.79; +10,997% relative), but this is not a replacement specification or a rescue result. The primary frozen sample and metric remain unchanged.

## Independent reproduction

A materially separate standard-library CSV/gzip + NumPy implementation rebuilt the raw catalogue cohort, all 1,167 candle-member hashes, strict adjacent-day returns, winsorized leave-one-out peer returns, rolling lower-tail beta, training/OOS rows, QR-based per-symbol fits, date-first QLIKE and the 5,000-draw bootstrap. It reproduced 404 model-ready symbols, 249,162 training rows, 136,148 OOS rows and 337 OOS dates. Maximum absolute difference in the daily QLIKE-difference series was **6.33e−8**. Independent baseline, augmented and delta means were 5.8053532432, 281927.7770354446 and 281921.9716822014; the independent interval matched to displayed precision.

See [independent reproduction](INDEPENDENT_REPRODUCTION.md) and [machine-readable results](results.json).

## Process deviation

**Process deviation:** An initial exploratory implementation used pandas' default `pct_change` fill behavior, which could bridge missing calendar-day bars. That preliminary output was discarded after code review. The strict 86,400-second adjacent-day rule was then added to the freeze and the final result recomputed from raw data. Because a preliminary outcome had been seen before this implementation correction, the final experiment is exploratory rather than fully confirmatory; no threshold, target, cohort or decision rule was changed.

## Interpretation and limitations

- The frozen lower-tail peer-beta augmentation is rejected for this downside-HAR forecasting design on the pinned current-active survivor cohort.
- The augmented model exhibits extreme coefficient/feature extrapolation and loss concentration; this is a failure of the frozen forecasting specification.
- The 404 model-ready contracts were all raw typeLabel 0. The test therefore does not establish all-category predictive performance.
- Equal-weight peer returns across quote denominations are percentage-return proxies, not numeraire-normalized portfolio P&L.
- Current-active catalogue survivorship remains; historical listing/delisting completeness is not established.
- The final result is exploratory, not confirmatory, because the strict adjacent-day return correction followed a discarded preliminary implementation run.
- The result is forecast-only, not causal evidence, a portfolio test or trading alpha.
- Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.
- No new MEXC requests, workflows/dispatches, protected-panel access, trading/capital, credential, schedule or external automation changes were made.
