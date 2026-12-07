# MEXC volatility compression and forward three-day realized volatility

**Disposition: exploratory volatility-forecast diagnostic; not a trading strategy or evidence of independent confirmation.**

- Fixed cohort: 256 current-catalogue survivor contracts.
- Common candle calendar: 2024-12-07T00:00:00Z through 2026-12-07T00:00:00Z (731 daily bars).
- Signal events: 221 non-overlapping events; development 154, chronological holdout 67.
- First/last signal day: 2025-02-10T00:00:00Z / 2026-12-02T00:00:00Z.
- Input candle SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.

## Primary and quintile results

| Segment | Events | Mean Spearman IC | Median IC | Mean bottom/top RV3 ratio | Bottom quintile exceeds top |
|---|---:|---:|---:|---:|---:|
| All | 221 | 0.120058 | 0.127543 | 0.772021 | 12.7% |
| Development | 154 | 0.113483 | 0.120079 | 0.796465 | 14.9% |
| Chronological holdout | 67 | 0.135171 | 0.140416 | 0.715834 | 7.5% |

The expected direction was a negative cross-sectional IC and a bottom/top forward-volatility ratio above one. The statistics are reported without a pass/fail promotion threshold.

## Descriptive uncertainty

- Mean event-level IC 95% circular moving-block bootstrap interval: [0.088836, 0.152492].
- Mean event-level bottom/top RV3 ratio 95% interval: [0.729695, 0.812112].
- Bootstrap: 2000 replications, block length 5 non-overlapping events, seed 20261208.

## Compression deciles

| Compression decile (low to high) | Symbols | Mean forward RV3 |
|---:|---:|---:|
| 1 | 25 | 0.06888957 |
| 2 | 26 | 0.07041764 |
| 3 | 25 | 0.07038851 |
| 4 | 26 | 0.07128709 |
| 5 | 26 | 0.07152575 |
| 6 | 25 | 0.07282693 |
| 7 | 26 | 0.07375454 |
| 8 | 25 | 0.07532272 |
| 9 | 26 | 0.08077992 |
| 10 | 26 | 0.09868770 |

Spearman correlation between decile number and event-averaged forward RV3: 0.987879.

## Frozen method

- Normalized range: (high[d] - low[d]) / close[d-1].
- Compression ratio: mean of the five completed normalized ranges at t-4..t, divided by the median of the immediately preceding 60 ranges at t-64..t-5.
- Target: square root of the sum of squared log close-to-close returns over the next three daily intervals.
- Sample frequency: every three common daily bars; all 256 symbols must be present at every event.
- Exactly 51 symbols per bottom and top quintile; ties follow the ascending compression-ratio and symbol sort.
- No parameter search, threshold optimization, P&L, portfolio, funding predictor, fee/slippage model or trading simulation.

## Limitations and interpretation

- The underlying daily price panel has been used in prior repository research, including the 256-contract 50-day trend-versus-HODL study and the CLV close-pressure study. The chronological holdout is hypothesis-specific exploratory validation, not pristine untouched market history or independent confirmation.
- The selected instruments are current-catalogue survivors; historical listing/delisting completeness is not established.
- Daily normalized high-low range and close-to-close RV3 are OHLC proxies, not intraday realized volatility.
- This is a volatility-forecasting diagnostic, not a directional strategy or a portfolio backtest.
- Daily OHLC range is a proxy for volatility; no intraday realized-volatility data is available in this panel.
- A negative IC or high bottom/top ratio is evidence about association in this sample, not proof of causal volatility expansion or executable profitability.
- The chronological holdout uses data already present in prior repository analyses. It is not pristine unseen data.

## Reproducibility

- Script SHA-256: c005b2f0ab5506c22d237c3217c05312d616274a5e1adfaed72c0965a2b7e11d.
- Preregistration SHA-256: 161e9105dcfb6110e34d40d5d01afc26d2769d2e6591605cef1d4333cd0aa3fd.
- Source manifest SHA-256: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f.
- Candle panel SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.
- The shared input loader verifies both committed panel hashes, cohort membership, row counts, UTC daily timestamps, monotonicity, gaps and OHLC invariants before this study runs.
- Source acceptance: NOT_ESTABLISHED; historical-universe acceptance: NOT_ESTABLISHED.
