# Independent reproduction — raw typeLabel cross-label lead-lag

## Independent path

The independent path used Python standard-library `zipfile`, `gzip`, `csv`, `json`, `math` and a separate in-memory aggregation loop. It did not use pandas to parse candle data. It rebuilt the exact active cross-margin USDT membership from `raw/contract_detail.json`, read each pinned candle member, admitted only valid adjacent UTC 86,400-second close pairs, and computed the label/date medians when at least 20 returns were present.

## Checks

| Check | Independent result |
|---|---:|
| Exact active cross-margin cohort | 1,167 |
| Active USDT typeLabel 0 | 697 |
| Active USDT typeLabel 2 | 396 |
| Two-label paired dates | 403 |
| Initial training rows | 241 |
| OOS dates | 162 |
| Max absolute difference vs primary aggregate input | 3.47e-18 |
| Baseline OOS MSE | 0.00011525420214721075 |
| Augmented OOS MSE | 0.00011770640422236572 |
| Augmented-minus-baseline | +0.0000024522020751549723 |
| Seven-date circular bootstrap 95% interval | [+0.0000002265752221, +0.0000049625656913] |

The independent parser also rechecked all 1,167 candle and funding member SHA-256 values against `coverage.csv`; zero mismatches were found. Aggregate active-panel row counts reconcile to 619,271 candles and 1,808,234 funding observations.

## Conclusion

The primary result is independently reproduced and remains **TEST_COMPLETED_REJECT**. The augmented model worsens OOS MSE and its paired block interval is wholly positive. The cross-label coefficient is not statistically distinguishable from zero under HAC(7).

The independent reconstruction verifies the pinned archive and empirical computation, not the historical completeness of the MEXC universe. It does not convert the forecast diagnostic into causal evidence or trading alpha.
