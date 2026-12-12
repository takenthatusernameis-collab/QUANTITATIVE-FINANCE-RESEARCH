# Independent audit — volume-conditioned downside pressure

## Independent path

`independent_reproduce.py` uses Python standard-library ZIP/GZIP/CSV parsing and NumPy least squares. It does not import the primary pandas implementation. It rechecks the exact archive SHA-256, ZIP CRC, the 1,167-symbol predicate, row-local OHLC invariants, the feature construction, training-only symbol demeaning, weighted pooled OLS, OOS date-first loss and circular seven-date bootstrap.

## Reproduction

| Quantity | Primary | Independent |
|---|---:|---:|
| Training rows | 187,436 | 187,436 |
| Training symbols | 241 | 241 |
| OOS rows | 170,387 | 170,387 |
| OOS symbols | 241 | 241 |
| OOS dates | 707 | 707 |
| Baseline MSE | 1.6208640440224482 | 1.6208640440224482 |
| Augmented MSE | 1.6221119842193272 | 1.6221119842193272 |
| Augmented-minus-baseline | 0.001247940196878911 | 0.0012479401968789063 |
| 95% block interval | [−0.0018727777674905541, 0.0048566587887757745] | [−0.001872777767490545, 0.004856658788775763] |

Baseline coefficients: `[0.018998848347328567, 0.005209642131474826]` primary; `[0.018998848347328567, 0.005209642131474823]` independent.

Augmented coefficients: `[0.007825789210863727, 0.01885523024292276, -0.04125696828510129]` primary; `[0.007825789210863719, 0.018855230242922773, -0.04125696828510131]` independent.

## Audit findings

- Archive hash and ZIP CRC pass.
- Current active cross-margin predicate reconciles to 1,167 unique symbols from 1,180 catalogue records.
- All categories and quote denominations remain in catalogue membership; model readiness is separate.
- No look-ahead: amount median, return scale and symbol means are computed only from data available before each target; model coefficients are fitted on training dates only.
- Target is next recorded daily bar; no synthetic bars, forward fill, interpolation or gap bridging.
- The 2024-12-31 target date is excluded between training and OOS.
- Forecast metrics are not trading alpha; no portfolio or costs were tested.

**Audit disposition: PASS for computational reproduction.** Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
