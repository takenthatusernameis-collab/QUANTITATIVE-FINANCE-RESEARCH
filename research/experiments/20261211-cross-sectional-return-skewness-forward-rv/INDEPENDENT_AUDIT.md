# Independent audit — cross-sectional left-skewness forward-RV test

The primary runner used pandas/NumPy/SciPy over the extracted archive. This independent implementation used Python standard-library ZIP/gzip/CSV parsing and NumPy OLS, without importing the primary analysis module.

Verified:
- archive SHA-256 exactly matched the frozen source hash;
- ZIP CRC passed;
- exact 1,167-symbol Trend Quality membership predicate reconstructed;
- six quarantined symbol/timestamp rows excluded exactly;
- no date gap bridged in any 20-return predictor or five-return target window;
- 1,527 date cross-sections with at least 100 ready instruments;
- 454 training and 1,066 OOS observations;
- training/OOS boundary kept separate by the five-session target purge;
- coefficients, smearing, OOS QLIKE and 5,000-draw seven-observation circular block interval independently reproduced.

| Quantity | Primary | Independent |
|---|---:|---:|
| Training skew coefficient | 0.014944155962 | 0.014944155962 |
| Baseline QLIKE | 0.285614598572 | 0.285614598571 |
| Augmented QLIKE | 0.287980159808 | 0.287980159809 |
| Delta | 0.002365561237 | 0.002365561237 |
| CI lower | -0.000219642258 | -0.000219642258 |
| CI upper | 0.005122102202 | 0.005122102202 |

The result is reproducible and remains TEST_COMPLETED_INCONCLUSIVE. It is exploratory forecast evidence only. No source or historical-universe acceptance is implied.
