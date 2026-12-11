# Independent numerical audit

The pinned ZIP was independently hashed before parsing: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`, matching the task's expected SHA-256. ZIP CRC validation passed.

The primary calculation used an explicit instrument-dummy OLS design. The independent audit used within-instrument demeaning (Frisch–Waugh–Lovell) to estimate common slopes, then reconstructed instrument intercepts from training residual means. This is a distinct numerical path.

| Quantity | Primary | Independent |
|---|---:|---:|
| Baseline OOS mean date QLIKE | 1.583029915879 | 1.583029915879 |
| Augmented OOS mean date QLIKE | 1.577784327009 | 1.577784327009 |
| Difference | -0.005245588869 | -0.005245588869 |
| Standardized entropy slope | -0.043115114377 | -0.043115114377 |

Maximum absolute discrepancy between the two 1,068-row date-level loss series: 1.80e-13.

The 5,000-draw seven-date circular bootstrap used NumPy's PCG64 generator with seed 20261211. The interval was [-0.01322736, +0.00367503], crossing zero. The statistical disposition is therefore INCONCLUSIVE under the frozen rule.

The audit verifies arithmetic and model reproduction, not catalogue exhaustiveness, historical survival bias, source acceptance or external validity.
