# Independent audit — MEXC cross-sectional dispersion forecast

**Audit date:** 2026-12-10  
**Disposition:** Original hypothesis remains **INCONCLUSIVE — NOT ADVANCED**. This audit corrects a material metric-labeling defect; it does not promote the hypothesis.

## Independent input reconstruction

Downloaded the already-created workflow artifact 16097339015 (run 47902763003), with no market-data requests. The ZIP is 30,192,876 bytes, 2,376 members, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`; ZIP integrity passed. Embedded coverage CSV SHA-256 is `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.

All 256 selected raw candle members and all 256 funding members passed their per-member hashes. The deterministic rebuild reproduced:
- Candle panel: 347,594 rows, SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Funding panel: 679,301 rows, SHA-256 `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Sorted cohort: 256 symbols, digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.

The rebuilt panel bytes also match the already committed canonical files. No funding values were used by the forecast.

## Corrected OOS R-squared

The original implementation used:

`1 - SSE(y_validation, mean(y_development)) / SSE(y_validation, mean(y_validation))`

and labeled the resulting **-5.5993049739** as model OOS R². That is not model OOS R²: it evaluates the development-mean forecast against validation-mean variation and does not use either model's predictions.

Using the frozen development-mean benchmark denominator, independently reconstructed model validation forecasts give:

| Forecast | Correct OOS R² |
|---|---:|
| Development-mean benchmark | 0.000000 |
| Baseline (RV1/RV7/RV28) | 0.5981819537 |
| Augmented (+ dispersion) | 0.5986766459 |

The augmented model's incremental OOS R² over the baseline is only **0.0004946922**. The previously reported -5.599305 is therefore materially mislabeled and is not the model OOS R². The corrected values are reported separately; the historical RESULTS.json is preserved unchanged.

## Independent numerical replication

| Metric | Baseline | + dispersion |
|---|---:|---:|
| Validation mean QLIKE | 0.3979689493 | 0.3996612458 |
| Validation log-RMSE | 1.1061940198 | 1.1051341950 |
| Correct model OOS R² | 0.5981819537 | 0.5986766459 |

- Paired QLIKE improvement (baseline minus augmented): **-0.0016922965**.
- 7-date circular bootstrap, 5,000 replicates, seed 20261209: **[-0.0064761926, +0.0031248219]**.
- QLIKE improved on 49/139 validation dates (35.25%).
- Largest five positive date contributions: 42.18%; largest single positive date: 15.22%.
- Largest asset contribution to pooled validation dispersion: 28.61% (TAIKO_USDT); top five: 39.38%.

QLIKE and log-RMSE exactly reproduce the original aggregate values. The bootstrap interval also reproduces exactly. The dispersion feature marginally improves the corrected OOS R² relative to the development-mean benchmark, but its incremental gain over the already-fitted baseline is tiny, while the primary paired QLIKE metric worsens. The original inconclusive disposition remains appropriate.

## Chronology and final-segment isolation

The outcome matrix contained exactly 584 bars, indices 0–583, ending 2026-07-13. The 139 validation origins were 438–576 and each target ended by 583. Indices 584–730 were not converted to numeric prices or used in the audit calculations. The row parser reads timestamp and field strings, then applies the timestamp cutoff before converting close values. A sentinel test in the independent audit tests this ordering.

## Provenance qualification

The preregistration is preserved. Its two implementation hashes are distinct because the initial attempt materialized the full 731-bar return array; those preliminary outputs were discarded. The corrected implementation was then frozen before corrected outcomes. The committed implementation is a cleaned reproduction of that corrected local script, not byte-identical to it; no stronger provenance claim is made. The corrected result replay SHA-256 recorded by the original run remains `c5e33755dd19ba894232105495ca61f4f466d10ca93ba61fff86bcd68feb833d`.

## Final disposition and limits

**INCONCLUSIVE — NOT ADVANCED.** The corrected OOS R² is positive for both models, but the augmented model's QLIKE is worse and its incremental OOS R² is negligible. The validation set is short and previously exposed; this is exploratory predictive evidence, not pristine OOS, causality or tradability. The 256 symbols are current-catalogue survivors. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.

No hypothesis tuning, new data requests, new workflows, future capture, paper/mock trading, live orders, capital deployment, credentials or external automation changes occurred.
