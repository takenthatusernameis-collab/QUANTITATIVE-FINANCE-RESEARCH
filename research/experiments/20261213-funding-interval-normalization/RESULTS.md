# Results — MEXC funding interval normalization

**Disposition: TEST_COMPLETED_REJECT.** The preregistered positive-direction hypothesis is rejected. Longer inter-settlement intervals are associated with *lower*, not higher, absolute per-event funding-rate magnitude after symbol and UTC-date fixed effects. The full-sample coefficient is **−0.240899** (two-way cluster 95% CI **[−0.323902, −0.157896]**, p = 1.96×10⁻⁸). This is a descriptive event-measurement result only—not a forecast, causal claim, carry strategy or trading alpha.

## Source and coverage

- Exact archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Source run/artifact: **48133793141 / 16212166674**.
- Exact cross-margin cohort: **1,167 / 1,180**; all 1,167 were retained in the audit.
- Per-member hashes: **1,167 candle** and **1,167 funding** files verified against `coverage.csv`; no mismatches.
- Funding rows: **1,808,234**; eligible immediately-consecutive intervals: **1,801,193**; irregular consecutive gaps outside the frozen grid: **5,874**; duplicate timestamps: **0**; invalid rate/timestamp rows: **0 / 0**.
- Funding timestamp order was checked across the complete cohort: **0 backward timestamps and 0 duplicates**.
- Eligible intervals cover **1,164 symbols**, **540 UTC dates** (2025-06-17 to 2026-12-08) and **362,960 symbol-date cells**.
- The full cohort retains 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified contracts, plus all quote and settlement denominations. Exact counts are in `results.json`.

## Frozen model and result

Feature: (x=\log(\text{elapsed interval hours}/4)). Outcome: (y=\log(1+10{,}000\times|\text{event funding rate}|)). Event observations were aggregated to symbol × UTC-date means and weighted by event count, as preregistered. The model uses symbol and UTC-date fixed effects with two-way cluster-robust uncertainty by symbol and date.

| Sample | Cells | Events | Symbols | Dates | Coefficient | 95% two-way cluster CI | Partial within R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 362,960 | 1,801,193 | 1,164 | 540 | **−0.240899** | [−0.323902, −0.157896] | 0.01942 |
| Train (<2026-04-01) | 143,399 | 768,676 | 654 | 288 | −0.093058 | [−0.183460, −0.002656] | 0.00304 |
| Holdout (≥2026-04-01) | 219,561 | 1,032,517 | 1,164 | 252 | −0.565502 | [−0.695420, −0.435583] | 0.06439 |

The full-sample weighted within-FE feature variance is **0.076189**, matching the preregistered pre-outcome value 0.07619. The coefficient is negative in both chronological segments; the later holdout estimate is substantially more negative.

## Event-duration summaries

| Interval | Events | Mean absolute event rate | Median absolute event rate | Mean absolute rate per hour (bps) |
|---|---:|---:|---:|---:|
| 1h | 124,911 | 0.00047855 | 0.00006200 | 4.7855 |
| 4h | 1,213,247 | 0.00016389 | 0.00005000 | 0.4097 |
| 8h | 463,035 | 0.00015509 | 0.00010000 | 0.1939 |

The seven-day circular date-score bootstrap sensitivity gives a 95% interval **[−0.322161, −0.148529]** (median −0.245314; 5,000 draws). This is a **linearized influence-function block sensitivity**, not a full repeated model-refit bootstrap. Its sign agrees with the primary interval. Leave-one-symbol-out estimates for the eight most influential symbol-score contributions range from −0.243831 to −0.240840; all remain negative and their two-way cluster intervals remain below zero.

## Interpretation and limitations

The negative result contradicts the preregistered accumulation prediction. One-hour events have larger absolute per-event funding rates than four- and eight-hour events in this current-active survivor-conditioned archive. This does **not** establish why the pattern occurs, whether per-hour rates are comparable economic cashflows, or whether interval duration is known before settlement. MEXC `settleTime` is an event timestamp; publication/availability time is not established. The archive is not proof of an exhaustive historical listing/delisting universe.

No gaps were bridged, observations imputed or quarantined candle rows touched. No protected separate 256-panel indices 584–730 were accessed. No new market-data requests, workflows/dispatches, future capture, trading, credentials, schedule/cron or external automation changes occurred.

**Source acceptance: NOT_ESTABLISHED. Historical-universe acceptance: NOT_ESTABLISHED. No validated/promotable trading alpha is established.**
