# MEXC cohort breadth and forward three-day return

**Disposition: exploratory aggregate-market forecast diagnostic; not a trading strategy or independent confirmation.**

- Fixed cohort: 256 current-catalogue survivor contracts.
- Common calendar: 2024-12-07T00:00:00Z through 2026-12-07T00:00:00Z (731 daily bars).
- Scheduled / valid / invalid events: 221 / 221 / 0.
- Development / holdout events: 154 / 67.
- Development-fitted breadth coefficient: 0.00698907981.
- Full-sample descriptive breadth coefficient: 0.007034983699.
- Holdout RMSE, full / baseline: 0.05339722247 / 0.05364474154.
- Holdout MAE, full / baseline: 0.03985405526 / 0.03988554723.
- Mean paired squared-error improvement (baseline minus full): 2.649492753e-05.
- Full-sample beta breadth block-bootstrap 95% interval: [-0.01075075006, 0.0247300759].

## Model and interpretation

The full model uses prior-60-day standardized positive breadth, same-day cohort return, prior five-day cohort momentum and prior five-day cohort volatility. The nested baseline omits breadth. Coefficients are fitted on the first 70% of valid scheduled events; holdout predictions use fixed development coefficients. Full-sample and holdout-only coefficients are descriptive, not fitted forecast models.

The coefficient and bootstrap interval describe association, not causation. The holdout is hypothesis-specific exploratory validation because the underlying panel has prior repository exposure.

## Limitations

- 256 instruments are a current-catalogue survivor cohort; historical MEXC universe acceptance is not established.
- Panel has prior repository exposure; chronological holdout is hypothesis-specific exploratory validation, not pristine untouched OOS.
- This is an aggregate association/forecast diagnostic, not causation, profitability or a trading strategy.
- Equal-weight mean constituent log return is a cohort statistic, not a simulated account return.
- No funding feature, execution costs, portfolio construction or trading simulation is included.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Reproducibility

- Script SHA-256: 8918a2a9827d60a4df8d6d3da071794310cc2aec00e9a1d062da6339b853aa0c.
- Preregistration SHA-256: 907e7a938827a632a474bbab214d4ce65b90fe2411436baa980e60bd3680bd6d.
- Source manifest SHA-256: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f.
- Candle panel SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.
- Shared input loader verifies panel hashes, cohort membership, row counts, UTC timestamps, continuity and OHLC invariants before analysis.
