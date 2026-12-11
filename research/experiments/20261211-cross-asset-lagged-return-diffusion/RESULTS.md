# Cross-asset lagged-return information diffusion — 2026-12-11

**Disposition: TEST_COMPLETED_REJECT.** Adding the same-category strict leave-one-out peer return worsened chronological OOS date-first MSE by 0.2490%; the 95% seven-date moving-block interval for augmented-minus-baseline loss was entirely positive [0.0000013966, 0.0000128870]. This is a forecast diagnostic, not trading alpha.

## Data and coverage
- Exact archive: Actions run 48133793141 / artifact 16212166674.
- ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; ZIP CRC passed.
- Catalogue: 1,180 records; exact Trend Quality rule selected 1,167 perpetuals.
- Category membership: 776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified.
- 1,165 candle files loaded; BSTOCK_USDT and MODSTOCK_USDT were missing/unreadable.
- 159 instruments met training/OOS minimums; 107,788 training rows; 169,812 OOS rows over 1,068 dates.
- OOS readiness: crypto 131 symbols / 139,908 observations; unclassified 28 / 29,904. Equity, commodity and FX had no OOS contributors. This is model readiness, not universe-membership exclusion.

## Results
| Metric | Baseline | Augmented |
|---|---:|---:|
| Date-first MSE | 0.0027934931 | 0.0028004487 |

- Difference: +0.0000069555; relative change +0.2490% (worse).
- Peer coefficient: -0.056480, opposite the positive slow-diffusion prediction.
- 95% circular seven-date block interval: [+0.0000013966, +0.0000128870].

The interval is wholly above zero; the augmented forecast is worse. Reject this daily same-category specification for this current-catalogue survivor cohort. This does not reject all intraday information-diffusion mechanisms.

## Independent reproduction
The exact archive was analyzed twice. Both runs produced byte-identical result JSON, SHA-256 6406151a82b298929da238b51fa1f607dcf8c4d5ff9678b4eb5fd8b2860d2030. The archive hash and CRC were checked; the exact 1,167-contract eligibility predicate, consecutive daily returns, strict leave-one-out peer construction, chronological split and training-only estimation were enforced.

## Literature and limitations
Guo, Sang, Tu and Wang, *Cross-cryptocurrency return predictability*, Journal of Economic Dynamics and Control 163 (2024), Article 104863, reports cross-cryptocurrency return predictability on Binance, using higher-frequency data. This MEXC daily-frequency replication is not a novelty claim: https://doi.org/10.1016/j.jedc.2024.104863

Daily OHLCV cannot resolve minute-scale lead-lag. Only 159 instruments met model-specific history thresholds, and OOS contributors were crypto and unclassified only. Current-catalogue survivorship and historical delisting/eligibility remain unresolved. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The in-session design freeze is exploratory, not confirmatory. No portfolio, fees, funding, turnover or strategy alpha was tested.

**Conclusion:** TEST_COMPLETED_REJECT. Do not tune, re-window or reopen. No validated/promotable trading alpha is established.
