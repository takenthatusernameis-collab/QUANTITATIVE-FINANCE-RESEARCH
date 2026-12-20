# 60-return Sortino: incremental cross-sectional predictive content

**Disposition:** `TEST_COMPLETED_INCONCLUSIVE`  
**Claim class:** forecast-only; not trading alpha.  
**Primary endpoint:** 5-calendar-day OOS partial Spearman IC, conditional on trailing momentum and realized volatility.

## Main result

- OOS 5-day partial Sortino IC: **0.01081**; 95% circular 40-day block CI [-0.00544, 0.02712], two-sided centered bootstrap p=0.1894.
- OOS 5-day Sortino top-minus-bottom decile spread: **0.6712%** per five calendar days; 95% block CI [-0.3073%, 1.7041%], p=0.2009.
- OOS daily cross-sections: 702 effective date observations; median eligible cross-section 501 instruments.
- Training-vs-OOS median 5-day eligible cross-section: 147 vs 501; the changing available cohort is a material composition limitation.

## Training and OOS screening summary

| Horizon | Split | Dates | Median eligible symbols | Sortino IC | Partial Sortino IC | Momentum IC | Volatility IC | Sortino decile spread |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1d | TRAINING | 1,095 | 147.0 | -0.04842 | 0.00166 | -0.04022 | -0.07122 | 0.0442% |
| 1d | OOS_SCREENING | 706 | 501.0 | -0.01579 | 0.00445 | -0.00207 | -0.06588 | 0.0915% |
| 5d | TRAINING | 1,095 | 147.0 | -0.05436 | 0.00791 | -0.04700 | -0.09252 | 0.0431% |
| 5d | OOS_SCREENING | 702 | 501.0 | -0.00188 | 0.01081 | 0.01999 | -0.10752 | 0.6712% |
| 20d | TRAINING | 1,095 | 147.0 | -0.06048 | 0.01469 | -0.04935 | -0.13292 | -1.3667% |
| 20d | OOS_SCREENING | 687 | 496.0 | -0.00709 | 0.02021 | 0.02147 | -0.15724 | 1.8532% |

## Block-bootstrap inference

| Horizon | Split | Metric | Mean | 95% CI | Centered p | Dates |
|---:|---|---|---:|---:|---:|---:|
| 1d | TRAINING | partial_sortino_ic | 0.00166 | [-0.00530, 0.00870] | 0.6237 | 1,095 |
| 1d | TRAINING | sortino_decile_spread | 0.00044 | [-0.00091, 0.00184] | 0.5312 | 1,095 |
| 1d | OOS_SCREENING | partial_sortino_ic | 0.00445 | [-0.00199, 0.01059] | 0.1509 | 706 |
| 1d | OOS_SCREENING | sortino_decile_spread | 0.00091 | [-0.00089, 0.00272] | 0.3163 | 706 |
| 5d | TRAINING | partial_sortino_ic | 0.00791 | [-0.00475, 0.02117] | 0.2169 | 1,095 |
| 5d | TRAINING | sortino_decile_spread | 0.00043 | [-0.00530, 0.00565] | 0.8731 | 1,095 |
| 5d | OOS_SCREENING | partial_sortino_ic | 0.01081 | [-0.00544, 0.02712] | 0.1894 | 702 |
| 5d | OOS_SCREENING | sortino_decile_spread | 0.00671 | [-0.00307, 0.01704] | 0.2009 | 702 |
| 20d | TRAINING | partial_sortino_ic | 0.01469 | [-0.00478, 0.03424] | 0.1494 | 1,095 |
| 20d | TRAINING | sortino_decile_spread | -0.01367 | [-0.03964, 0.01107] | 0.3118 | 1,095 |
| 20d | OOS_SCREENING | partial_sortino_ic | 0.02021 | [-0.00618, 0.04692] | 0.1334 | 687 |
| 20d | OOS_SCREENING | sortino_decile_spread | 0.01853 | [-0.01440, 0.04999] | 0.2589 | 687 |

## Block-length sensitivity

The preregistered 40-day block length remains the primary result. As a post-hoc robustness check, the five-day OOS intervals were recalculated with 20- and 60-day circular blocks. Both alternative block lengths also produce confidence intervals crossing zero for the partial IC and decile spread; the decision is not driven by choosing the 40-day block length. See `BLOCK_LENGTH_SENSITIVITY.csv`.

## Frozen method

- Universe: every one of the 1,180 perpetual instruments in the pinned 2026-12-08 MEXC catalogue snapshot. The current survivor panel is not proven historically exhaustive.
- Features: 60 consecutive observed close-to-close returns; raw zero-target Sortino, compounded 60-day momentum, and 60-day sample volatility.
- Outcomes: point-to-point close return at 1, 5 and 20 calendar-day horizons; both endpoints must be observed. No interpolation or forward fill.
- Partial rank IC: residual correlation of Sortino and future-return ranks after controlling for momentum and log-volatility ranks.
- Decile spread: within-date top Sortino decile average forward return less bottom Sortino decile average forward return, with deterministic tie handling.
- Training: 2022-01-02 to 2024-12-31. OOS screening: 2025-01-01 to 2026-11-18 (the 20-day horizon's last eligible signal date).
- Inference: 2,000-replicate circular moving-block bootstrap, 40 calendar-day blocks, date-level series; seed 20261220.

## Data and validation

- Pinned source archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; acquisition run `48133793141`.
- Verified candle files: 1180/1,180; candle rows: 620,033; quarantined malformed source rows retained as missing: 6.
- Source acceptance: `NOT_ESTABLISHED`; historical-universe acceptance: `NOT_ESTABLISHED`.
- Observed quote denominations: `{'USD': 10, 'USD1': 21, 'USDC': 41, 'USDT': 1108}`; settlement denominations: `{'ADA': 1, 'AVAX': 1, 'BTC': 1, 'DOGE': 1, 'ETH': 1, 'LINK': 1, 'LTC': 1, 'SOL': 1, 'SUI': 1, 'USD1': 21, 'USDC': 41, 'USDT': 1108, 'XRP': 1}`.
- Independent scalar reproduction: `PASS` across 72 date/horizon samples; maximum absolute difference across standalone IC, partial IC and decile-spread calculations 2.5e-16.
- No-lookahead perturbation: `PASS`; changing a future close leaves all trailing signal features unchanged.
- QA validates archive CRC, source-member hashes, output counts, deterministic reproduction and look-ahead boundary.

## Interpretation and limitations

This experiment asks whether the downside-normalized ranking contains incremental *forecast information* beyond momentum and volatility. It does not estimate a portfolio return and does not change any prior lookback/holding-period, rebalance-cadence, or cash-overlay result.

The OOS window is a screening split, not a pristine holdout: this same archive and period were used in earlier research. The current 1,180-instrument catalogue is a survivor snapshot; historical listing/delisting and source acceptance remain `NOT_ESTABLISHED`. The median eligible cross-section grows from 147 instruments in training to 501 in OOS screening, showing a material shift in data availability and cohort composition. The cross-sectional statistic treats each date as a common information set; block resampling handles serial dependence/overlapping outcomes at the date level but cannot eliminate cross-instrument dependence. Endpoint-only forward labels are not interpolated, and missing endpoint prices are excluded date by date.

No fees, spreads, depth, funding, collateral, margin or execution constraints are included. A positive IC would not establish causal or tradable alpha; it would justify a separately preregistered, chronological, point-in-time net-of-cost portfolio test. No result from this forecast diagnostic should be combined with, or substituted for, the previously published parameter-combination ledgers.

## Reproduction

```bash
python -m unittest -v test_sortino_incremental_predictive_content.py
python sortino_incremental_predictive_content.py --archive /path/to/mexc-historical-acquisition-48133793141.zip --output-dir ./results
```

Files: `PREREGISTRATION.md`, `sortino_incremental_predictive_content.py`, `test_sortino_incremental_predictive_content.py`, `DAILY_CROSS_SECTIONAL_PANEL.csv.gz`, `COVERAGE_SUMMARY.csv`, `BOOTSTRAP_SUMMARY.csv`, `BLOCK_LENGTH_SENSITIVITY.csv`, `UNIVERSE_COMPOSITION.csv`, `RESULTS.json`, `QA.json`.