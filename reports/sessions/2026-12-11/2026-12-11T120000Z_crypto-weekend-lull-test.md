# Session report — crypto perpetual weekend risk premium

**Date:** 2026-12-11  
**Prior assignment:** issue #90, fresh candidate discovery plus immediate empirical test  
**Disposition:** TEST_COMPLETED_REJECT  
**Wait requirement:** more than six minutes elapsed in repeated one-second terminal increments before repository reconciliation and analysis.

## Candidate screen

Three candidates were compared before outcome calculation:

| Candidate | Plausibility | Distinctness | PIT defensibility | Breadth | OOS feasibility | Materiality | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Crypto weekend absolute-return premium | 2 | 2 | 2 | 1 | 2 | 1 | 10/12 |
| Weekend share of traded volume | 2 | 1 | 2 | 1 | 2 | 1 | 9/12 |
| Day-of-week cross-sectional return spread | 1 | 0 | 2 | 1 | 2 | 1 | 7/12 |

The second candidate overlaps turnover/activity concentration research; the third overlaps prior return seasonality, momentum and reversal work. The weekend risk-premium candidate was selected as the least-overlapping feasible calendar-market-structure test. Literature already documents weekend crypto volatility/activity effects, so this is a venue/cohort replication rather than a novel anomaly claim.

## Execution

The pinned archive was downloaded from the exact GitHub Actions artifact and its SHA-256 independently verified. No market-data request was made. The repository's canonical category classifier and exact Trend Quality active cross-margin perpetual predicate were applied. This produced 401 crypto-classified eligible contracts in this archive version; all 401 had candle files.

The frozen test and full results are in [PLAN.md](../../research/experiments/20261211-crypto-weekend-volatility/PLAN.md) and [RESULTS.md](../../research/experiments/20261211-crypto-weekend-volatility/RESULTS.md). A second standard-library implementation independently reproduced the OOS result and bootstrap interval.

## Conclusion

The positive weekend volatility-premium hypothesis is rejected: OOS weekend absolute returns were lower than weekday values, with the 95% block interval entirely below zero and the same sign in 2024, 2025 and 2026-to-date. This is descriptive evidence, not forecast alpha, causal evidence or an investable strategy.

No new MEXC requests, workflow edits/dispatches, future capture, schedule changes, protected-index access, paper/mock trading, live trading, capital deployment, credentials or external automation changes occurred. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Classification-parity caveat

A material repository inconsistency was detected. The README's prior summary for this 1,180-record archive reports 776 crypto and 162 equity members. The fetched `research/mexc_data_completion.py` function `classify_mexc_category`, applied literally to the raw catalogue, yields 401 crypto and 552 equity members among 1,167 active cross-margin contracts (plus 22 commodity, 7 FX and 185 unclassified). The test and result use the exact function output (401 symbols) and must not be represented as the 776-symbol README cohort. This discrepancy was preserved for the successor to reconcile; no category count was silently altered.

