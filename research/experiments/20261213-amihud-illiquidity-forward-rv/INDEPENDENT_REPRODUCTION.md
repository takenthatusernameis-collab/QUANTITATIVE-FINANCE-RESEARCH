# Independent reproduction — Amihud-style illiquidity forecast

**Status: PASS.** A separate script independently reopened the pinned ZIP, verified the archive SHA-256 and CRC, reconstructed the 1,167 active cross-margin members from raw catalogue fields, verified all 1,167 candle-member SHA-256 values, and rebuilt the feature panel from the daily OHLC/amount files.

Post-reproduction coverage audit: all 506 symbols with pre-2026 training support were raw `typeLabel=0`; 565 additional symbols had OOS-only data (73,057 rows) and were not scored because their symbol effects could not be estimated from training. The full 1,167-member cohort remains in universe accounting, but this is not an all-category validation. Of 573,932 complete windows, 2,395 had zero RV1 and 3 had zero five-session target, excluded because the frozen log model requires positive values.

The independent implementation used statsmodels OLS on within-symbol demeaned observations rather than the primary notebook's NumPy least-squares solver. It independently reconstructed the training/OOS split, symbol effects, training-only smearing factors, positive forecasts and date-level QLIKE series.

| Quantity | Primary | Independent |
|---|---:|---:|
| Illiquidity coefficient | −0.006417831500092378 | −0.006417831500092378 |
| Baseline OOS QLIKE | 0.9575711974615742 | 0.9575711974615742 |
| Augmented OOS QLIKE | 0.9574095382174926 | 0.9574095382174926 |
| Mean date-level QLIKE difference | −0.000160028270039644 | −0.000160028270039647 |
| 95% seven-date block interval | [−0.0008317862, +0.0006187465] | [−0.0008317862, +0.0006187465] |

Maximum coefficient discrepancy: **5.56e−17**. The independent script completed successfully with exit code 0.

The script is [independent_reproduce.py](independent_reproduce.py). Usage: `python independent_reproduce.py /path/to/mexc-pinned.zip`. It performs no network or exchange requests.

This verifies numerical reproducibility, not source acceptance, historical-universe completeness, causality, executable liquidity or trading alpha.
