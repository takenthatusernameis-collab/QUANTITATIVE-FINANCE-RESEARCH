# MEXC cross-sectional dispersion and forward market RV3

**Disposition: exploratory aggregate-market forecast diagnostic; not a trading strategy or independent confirmation.**

- Fixed cohort: 256 current-catalogue survivor contracts.
- Common calendar: 2024-12-07T00:00:00Z through 2026-12-07T00:00:00Z (731 daily bars).
- Scheduled / valid / invalid events: 221 / 221 / 0.
- Development / holdout events: 154 / 67.
- Development-fitted dispersion coefficient: -7.658866771e-05.
- Full-sample descriptive dispersion coefficient: 0.0006731187759.
- Holdout RMSE, full / baseline: 0.03313413037 / 0.03312629468.
- Holdout MAE, full / baseline: 0.02784119121 / 0.02783691982.
- Mean paired squared-error improvement (baseline minus full): -5.191962485e-07.
- Full-sample beta dispersion block-bootstrap 95% interval: [-0.002726953533, 0.004081607446].

## Model and interpretation

The full model uses prior-60-day standardized population cross-sectional dispersion, same-day cohort return, prior five-day cohort momentum and prior five-day cohort volatility. The nested baseline omits dispersion. Coefficients are fitted on the first 70% of valid scheduled events; holdout predictions use fixed development coefficients. Full-sample and holdout-only coefficients are descriptive, not fitted forecast models.

The coefficient and bootstrap interval describe association, not causation. The holdout is hypothesis-specific exploratory validation because the underlying panel has prior repository exposure.

## Limitations

- 256 instruments are a current-catalogue survivor cohort; historical MEXC universe acceptance is not established.
- Panel has prior repository exposure; chronological holdout is hypothesis-specific exploratory validation, not pristine untouched OOS.
- This is an aggregate association/forecast diagnostic, not causation, profitability or a trading strategy.
- Forward market RV3 is the square-root sum of squares of the next three equal-weight cohort daily returns; it is not average constituent volatility.
- No funding feature, execution costs, portfolio construction or trading simulation is included.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Reproducibility

- Script SHA-256: 803b0cf7cf9dfc400d5e7ce79227873371c89c2b1a28eace4044a612927bbfdc.
- Preregistration SHA-256: c8ac4355a85f661e704f08752fa4124501208bb9d3ac3bcd11d30e6dd9d32f6e.
- Source manifest SHA-256: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f.
- Candle panel SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.
- Shared input loader verifies panel hashes, cohort membership, row counts, UTC timestamps, continuity and OHLC invariants before analysis.
