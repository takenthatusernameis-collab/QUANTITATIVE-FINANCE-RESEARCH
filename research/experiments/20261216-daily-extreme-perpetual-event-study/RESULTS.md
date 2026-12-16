# Daily extreme MEXC perpetual winners and losers — event study

**Disposition: TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**

**Source:** MEXC run 48133793141 / artifact 16212166674  
**Archive SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Pre-outcome design:** [PREREGISTRATION.md](PREREGISTRATION.md)

## Result

The study selected one daily winner and one daily loser on **2,162 dates** from the exact 1,167-member active cross-margin cohort. The mean winner-minus-loser open-to-open spread was not statistically distinguishable from zero at any horizon after 30-date moving-block inference and Holm correction. Both extremes had positive mean long-horizon price returns, but losers matched or exceeded winners at longer horizons. Chronological results were heterogeneous. No directional or tradable alpha is established.

## Source and coverage

- 1,180 MEXC perpetual catalogue records and 1,180 coverage rows retained.
- Exact ranking predicate yields 1,167 active cross-margin contracts; 13 records excluded only for source eligibility (8 `apiAllowed=false`, 5 not cross-margin).
- All 1,180 candle-member and 1,180 funding-member hashes verified; ZIP CRC passed.
- 620,033 candle rows and 1,812,557 funding rows in the full catalogue; 619,271 candle rows and 1,808,234 funding rows in the ranking cohort.
- Sanitized OHLCV rows had no timestamp/order or OHLC-invariant failures. The two zero-candle symbols (`BSTOCK_USDT`, `MODSTOCK_USDT`) and six quarantined OHLCV rows remain explicit.
- The ranking cohort is a current active cross-margin survivor cohort, not a historically complete MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen event and execution timing

At each completed UTC daily close, rank simple close-to-close returns only where adjacent observed daily bars are exactly 86,400 seconds apart. Select the maximum-return winner and minimum-return loser with symbol-ascending tie-breaks. Enter at the next observed daily bar open and measure 1, 2, 3, 5, 7, 14 and 30 subsequent observed daily intervals. Actual elapsed UTC time is retained; missing bars are not fabricated or bridged. Close-to-close forward paths are descriptive only.

Cross-sectional breadth: mean 283.2, median 180.5, range 44–1,151. No exact max/min ties occurred. The max-minus-min signal-return gap averaged 60.4% (median 43.9%).

## Primary open-to-open results

| Horizon | Winner mean (95% CI) | Loser mean (95% CI) | Winner − loser (95% CI) | Holm p, spread |
|---:|---:|---:|---:|---:|
| 1 | +0.53% [−0.61%, +1.67%] | +0.45% [−0.26%, +1.19%] | +0.08% [−1.31%, +1.33%] | 1.000 |
| 2 | +1.76% [−0.14%, +3.69%] | +0.50% [−0.53%, +1.53%] | +1.26% [−0.64%, +3.15%] | 1.000 |
| 3 | +1.95% [−0.38%, +4.35%] | +1.39% [−0.26%, +3.21%] | +0.55% [−1.88%, +2.95%] | 1.000 |
| 5 | +3.97% [+0.79%, +7.24%] | +2.76% [−0.08%, +6.09%] | +1.21% [−2.42%, +4.80%] | 1.000 |
| 7 | +5.26% [+1.25%, +9.50%] | +3.34% [+0.00%, +7.23%] | +1.92% [−2.03%, +6.23%] | 1.000 |
| 14 | +6.99% [+0.93%, +13.54%] | +9.62% [+2.05%, +19.22%] | −2.64% [−11.12%, +3.70%] | 1.000 |
| 30 | +13.80% [+4.27%, +24.21%] | +14.69% [+4.36%, +26.51%] | −0.89% [−10.43%, +8.81%] | 1.000 |

At 30 intervals, winner and loser median returns were negative despite positive means; the means are highly right-skewed. Both extremes exceeded the same-date universe mean in this sample, but this did not translate into a significant winner-versus-loser spread.

## Same-date rank-bucket baselines

These are gross open-to-open descriptive baselines, calculated on the same signal dates from the full rankable cohort. Rank buckets are formed from the signal-date close-to-close return ranking; they are not strategies or net tradable returns.

| Horizon | Equal-weight universe | Top return decile | Bottom return decile | Middle 40–60% |
|---:|---:|---:|---:|---:|
| 1 | +0.13% | +0.12% | +0.10% | +0.16% |
| 2 | +0.25% | +0.31% | +0.24% | +0.25% |
| 3 | +0.37% | +0.57% | +0.47% | +0.37% |
| 5 | +0.63% | +1.18% | +0.80% | +0.58% |
| 7 | +0.91% | +1.69% | +1.11% | +0.81% |
| 14 | +1.92% | +3.20% | +2.59% | +1.72% |
| 30 | +4.22% | +6.34% | +5.49% | +3.60% |

## Chronological stability

| Split | Dates before purge | Dates after 30-interval endpoint purge | 1-interval spread | 5-interval spread | 30-interval spread |
|---|---:|---:|---:|---:|---:|
| Development | 1,094 | 1,063 | +0.39% | +3.20% | +5.28% |
| Validation | 335 | 304 | +0.93% | −3.42% | −21.83% |
| Later exploratory, not untouched | 671 | 640 | -1.59% | +1.30% | +0.30% |

The later 2025–2026 period has prior repository research exposure and is not an untouched holdout.

**Reproducibility correction:** the retained ledger applies the frozen 30-observed-interval endpoint purge to both the selected winner and loser. Five additional later-window dates were removed because one selected extreme's 30-interval endpoint crossed 2026-12-03. The corrected later-window row is descriptive only and remains explicitly not an untouched holdout.

## Repeated selections and path diagnostics

Winners selected 449 unique symbols; losers selected 436. The most frequent winner accounts for 1.43% of events and the most frequent loser 1.90%. The top ten symbols account for 10.6% of winner events and 12.9% of loser events. Selections were predominantly crypto and unclassified, and overwhelmingly USDT-quoted.

At 30 intervals, event-side maximum favourable excursion averaged +97.5% for winners treated as long and +93.5% for losers treated as short. Mean adverse excursion was −35.7% and −29.2%, respectively. These are OHLC path diagnostics, not fills or executable returns.

## Independent reproduction

A separate raw ZIP CSV parser with NumPy `lexsort` reproduced all 2,162 daily winner and loser identities, signal returns and breadth values exactly. It also reproduced 1-, 5- and 30-interval winner/loser outcomes exactly and same-date universe means within 6.7e-16.

## Disposition and limitations

**INCONCLUSIVE / DESCRIPTIVE.** There is no statistically reliable winner-minus-loser spread at any tested horizon. The two extremes can both show positive average forward returns relative to the same-date universe at longer horizons, but results are heavily right-skewed and unstable across chronological splits. No net tradability analysis is attempted because historical spreads, depth, fills and market impact are unavailable.

The 1,167 contracts are a survivor-conditioned active cross-margin cohort; historical listing/delisting completeness is not established. The later exploratory window is not untouched. This event study is not causal evidence or validated trading alpha.

The full event and coverage ledgers are retained in this experiment directory and regenerated by build_ledgers.py. The independent pure-Python raw-archive path in independent_check.py reproduced all 2,162 event identities, signal returns, breadth and tie counts, plus the 1/5/30-interval selected open-to-open outcomes. Exact retained file sizes and SHA-256 values are recorded in LEDGER_CHECKSUMS.md; machine-readable primary/independent evidence is in REPRODUCTION_SUMMARY.json.

No new MEXC requests, workflow dispatches, protected-panel access or trading occurred.
