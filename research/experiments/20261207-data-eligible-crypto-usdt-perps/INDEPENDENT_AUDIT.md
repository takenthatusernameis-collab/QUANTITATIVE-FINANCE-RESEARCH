# Independent audit — MEXC 256-contract trend versus perpetual HODL

**Task:** `MEXC-256-TREND-HODL-INDEPENDENT-AUDIT-2026-12-08`  
**Audit completed:** 2026-12-08  
**Audited main HEAD:** `7e5945cf8e61fcfd837b0087c180605ef11b9ef4`  
**Parent acquisition/repair run:** [#47922699373](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47922699373)  
**Parent deterministic strategy CI:** [#47923803006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47923803006)  
**Parent raw artifact:** ID `16097339015`, run `47902763003`, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.

## Executive decision

**The published price-only results and the published funding-inclusive results are independently reproducible under the implementation's actual funding-boundary convention. One material specification/implementation discrepancy was found:** the task says funding events must be strictly inside each open-position interval, but `funding_by_interval()` assigns an event exactly at the right-hand daily open to the preceding interval. This is an endpoint inclusion, not a strictly-open interval.

I independently recalculated the funded results after excluding events exactly at either interval endpoint. The correction makes the equal-weight portfolio returns modestly worse and does **not** change the qualitative conclusion. The experiment remains an exploratory historical screen only; neither source acceptance nor historical-universe acceptance is established.

No strategy parameters were changed, no new MEXC requests were made, no forward/paper simulation was performed, and no live trading or capital deployment occurred.

## 1. Provenance and source audit

| Check | Result | Evidence |
|---|---|---|
| Exact current main SHA recorded | PASS | `7e5945c...` |
| Raw artifact identity | PASS | Artifact 16097339015, run 47902763003 |
| Raw ZIP SHA-256 | PASS | Recomputed SHA equals `901008ea...` |
| ZIP integrity/member count | PASS | 2,376 members; ZIP CRC test passed |
| Catalogue records | PASS | 1,184 unique symbols |
| USDT, non-stock, enabled perpetuals | PASS | Independently reconstructed 648 |
| Candle-source-complete members in that base cohort | PASS | 647 |
| Fixed data-eligible cohort | PASS | 256 symbols independently selected |
| Candle rows in selected cohort | PASS | 347,594 |
| Funding rows in selected cohort | PASS | 679,301 |
| Selected member SHA-256 checks | PASS | All 512 selected candle/funding member hashes matched coverage manifest |
| Funding page/count reconciliation | PASS | All 256 selected symbols; 826 reported pages in aggregate |
| Duplicate candle timestamps | PASS | 0 |
| Duplicate funding timestamps | PASS | 0 |
| Invalid OHLC rows / UTC daily timestamps | PASS | 0 / 0 |
| Funding UTC text mismatches | PASS | 0 |
| Funding count mismatches | PASS | 0 |

The independently reconstructed selection used the frozen data-only gates: current enabled MEXC perpetual, USDT quote, non-stock instrument, at least 730 daily candle rows, no internal daily gap, and reconciled funding history. It yielded the same 648 base instruments and 256 selected contracts as the committed source manifest. The cohort is a current-catalogue survivor sample, not a proven historical universe.

The raw artifact itself was verified byte-for-byte. The repository source manifest declares compact panel hashes of `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24` (candles) and `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed` (funding). I independently rebuilt the selected rows from the raw archive and verified counts and member hashes; the rebuilt gzip serialization was not byte-identical to the committed compact-panel serialization, so I do not claim to have independently recomputed those two compressed-file hashes.

## 2. Data and chronology checks

- All 256 symbols have a common 731-bar daily calendar from 2024-12-07 through 2026-12-07 UTC.
- The common price-only comparison uses 679 open-to-open intervals, from 2025-01-27 to 2026-12-07.
- The common funding-inclusive comparison uses 538 intervals, from 2025-06-17 to 2026-12-07.
- The signal uses the prior completed close and the close 50 bars earlier; execution is at the next daily open.
- The fixed-quantity position is maintained until a target change; entry, target change/reversal, and terminal flattening are charged.
- The funding panel contains settlement event times, not publication/availability times. Funding is therefore a realized-P&L input only, not a point-in-time predictive feature.
- Funding events are count-reconciled, but count reconciliation does not establish historical funding publication availability.

## 3. Independent numerical reconstruction

A separate audit implementation read the raw artifact directly, reconstructed the 256-symbol cohort, aligned daily opens, assigned funding events and calculated each symbol's fixed-quantity P&L without calling the repository strategy's aggregation functions.

### Published convention reproduced

At 8 bp fee plus 5 bp assumed slippage per traded side:

| Window | Portfolio | Independent return | Published rounded return |
|---|---|---:|---:|
| Price-only | HODL | -75.6177% | -75.6% |
| Price-only | 50d long/short | +5.5490% | +5.5% |
| Price-only | 50d long/flat | -55.3077% | -55.3% |
| Funding-inclusive | HODL | -53.8879% | -53.9% |
| Funding-inclusive | 50d long/short | -8.1561% | -8.2% |
| Funding-inclusive | 50d long/flat | -31.0690% | -31.1% |

Other independently reproduced cross-sectional summaries:

| Window | Trend beating HODL | Median trend | Median HODL | Median excess |
|---|---:|---:|---:|---:|
| Price-only | 157/256 (61.3%) | +10.2137% | -89.3390% | +90.5994% |
| Funding-inclusive | 139/256 (54.3%) | -11.7325% | -71.3775% | +40.3215% |

The independent reconstruction also matched the published cost-sensitivity portfolio returns at 0, 2.5, 5 and 10 bp slippage per side:

| Slippage / side | Price-only LS | Funding-inclusive LS |
|---:|---:|---:|
| 0 bp | +8.9375% | -5.9793% |
| 2.5 bp | +6.8658% | -6.8059% |
| 5 bp | +5.5490% | -8.1561% |
| 10 bp | +2.5866% | -11.2757% |

These are additive fixed-initial-capital sleeve results, not compounded account returns or executable margin performance.

## 4. Material discrepancy: funding interval endpoints

The task specification requires settlement events **strictly inside** an open-position interval. The implementation uses `bisect_left(daily_open_times, settle_time) - 1`, which assigns a settlement exactly at a daily open to the interval ending at that open. This implements a right-closed interval `(open_i, open_{i+1}]`, not a strictly-open interval `(open_i, open_{i+1})`.

Across the funded common sample, I counted **137,984 settlement events exactly at a daily-open boundary**. The event ordering at that timestamp is not established by the data. Under the task's literal strict-endpoint rule, those events must be excluded from both adjacent intervals.

### Corrected strict-endpoint sensitivity

| Portfolio | Published boundary convention | Strict endpoints excluded |
|---|---:|---:|
| Funding-inclusive HODL | -53.8879% | -55.6126% |
| Funding-inclusive 50d long/short | -8.1561% | -8.4770% |
| Funding-inclusive 50d long/flat | -31.0690% | -31.9573% |

Strict-endpoint long/short slippage sensitivity:

| Slippage / side | Corrected strict-endpoint LS |
|---:|---:|
| 0 bp | -5.8191% |
| 2.5 bp | -6.6457% |
| 5 bp | -8.4770% |
| 10 bp | -10.9920% |

The strict-endpoint cross-section still has 139/256 trend sleeves beating HODL; median trend return is -12.3629%, median HODL return -73.3121%, and median excess +40.2150%.

**Impact:** the endpoint convention changes the funding-inclusive figures but does not reverse their direction, turn the strategy into a positive-return portfolio, or alter the exploratory-only disposition. The price-only comparison is unaffected.

**Smallest correction for any future reuse:** change the funding interval assignment to include only events satisfying `open_i < settle_time < open_{i+1}`; add deterministic tests for events exactly at entry, strictly inside, exactly at exit, and outside the interval. Do not silently overwrite this experiment's published historical outputs. If the repository retains the original result, clearly label its endpoint convention; a corrected result should be a separately versioned artifact.

## 5. Remaining limitations and claim boundaries

- The catalogue is a single current response; pagination/exhaustiveness is not independently established.
- The cohort contains current enabled survivors. Historical delistings and point-in-time membership are unresolved.
- The 50-day parameter was selected after inspecting BTC/ETH. The 256-symbol expansion is not an untouched holdout and has no multiple-testing correction.
- Funding settlement timestamps are not funding publication/availability timestamps.
- The 8 bp taker fee and 0/2.5/5/10 bp slippage scenarios are assumptions, not reconstructed historical fee schedules or measured fills.
- Daily OHLC cannot establish intraday execution, spreads, depth, capacity, impact, borrow, margin or exchange liquidation.
- Perpetual HODL is not spot HODL.
- The 100%-of-sleeve loss cap is a simplified accounting stop, not exchange liquidation.
- The price-only and funding-inclusive windows answer different questions and must not be conflated.

The parent repair workflow [#47922699373](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47922699373) completed its source verification, build, strategy tests and byte-for-byte regeneration steps. The subsequent deterministic strategy CI [#47923803006](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47923803006) also passed. Those workflow checks establish reproducibility of the committed implementation, not correctness of the endpoint interpretation; the independent audit found the discrepancy above.

## 6. Final disposition

**No material defect was found in the price-only arithmetic or the published convention's reported portfolio/cross-sectional calculations. A material funding-boundary specification discrepancy was found and quantified.** Applying the task's strict endpoint rule makes the funded result somewhat worse and leaves the substantive interpretation unchanged.

Retain the historical experiment as **exploratory only** and annotate its funding endpoint convention. Do not promote, retune, reopen or describe it as a validated strategy. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## 7. Handoff to the next agent

The current README identifies `research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md` as the sole admitted next experiment. It is the canonical next-agent assignment; do not create a duplicate MAX task or revive the rejected 50-day momentum, daily reversal or all-pairs studies.

Before executing the MAX task, the next agent must:
1. Reconcile current `main` and the task's exact pinned input hashes/cohort.
2. Keep the task's fixed 256-symbol survivor cohort and offline-only boundary; no MEXC or other-venue network requests.
3. Enforce strict funding interval endpoints and add explicit entry/interior/exit-boundary regression tests. Funding remains realized P&L only, never a predictor.
4. Preserve the frozen signal direction, 30-day MAX definition, 51/51 legs, weekly rebalance, chronological segments, cost assumptions and excluded final segment. No parameter sweep or sign reversal.
5. Record the task's UTC start, cycle cap and hard deadlines before outcome calculation.
6. Report the exploratory status and source/historical-universe limitations; no paper simulation, live trading, capital deployment, new credentials or workflow/automation schedule changes.

The next task is the existing [MEXC Daily MAX Cross-Sectional Long/Short assignment](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md). This handoff is a priority correction and execution guard, not authorization to change the task's frozen hypothesis.
