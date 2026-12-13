# Session report — volatility-conditioned funding sign-reversal test

**Session date:** 2026-12-13  
**Preparation wait:** 38 terminal increments of 10 seconds (6m20s) completed from 07:50:07Z through 07:56:42Z.  
**Task:** issue #116; outcome-specific freeze committed at 2026-12-13T08:00:00Z.

## Preparation and repository reconciliation

Reconciled the current README, task #116, experiment registry, alpha leaderboard and open issue queue. The earlier #103 task was already closed; #116 was the current open successor. No historical task was revived.

## Candidate decision

Compared three mechanisms: volatility state → funding sign reversal after extreme funding; funding → future price volatility; and current static contract-risk metadata → funding reversal. Selected the first. Primary literature context included a 2026 SSRN working paper on volatility-conditioned correction time after extreme funding, a 2026 Journal of Empirical Finance paper on perpetual-futures predictors of Bitcoin volatility, and 2026 multi-venue funding-market studies. This is a bounded MEXC event-study replication, not a novelty or causal claim.

## Frozen design

The outcome-specific preregistration was committed as 1ea7f4ec6937a0c21b8afa00762f9c0579f95ce4 before sign-reversal outcomes were calculated. A related absolute-magnitude reversion feasibility preview had been inspected; this is explicitly disclosed and limits the strength of the selection claim.

## Source verification

Downloaded only the exact existing Actions artifact 16212166674. Its SHA-256 matched the frozen digest exactly. Reconstructed the exact 1,167 active cross-margin predicate from the raw MEXC catalogue. Verified coverage.csv SHA and both candle/funding member hashes for every eligible instrument (1,167/1,167). No new MEXC requests.

## Empirical result

A review caught an initial label bug: zero funding had been counted as a sign change. The frozen definition requires strictly opposite nonzero signs. The code was corrected to require a negative product of future and trigger rates, and every final label/model/metric was recomputed. Preliminary zero-counting results are superseded and excluded from the final report.

91,985 extreme funding episode starts with valid volatility features and complete 20–24h follow-up across 1,041 symbols. Train 35,269 events before 2026-04-01. Raw OOS 56,716 events; 54,921 retained in 18 training-supported metadata groups; 1,795 events from four new groups excluded. 252 OOS dates.

The strict outcome requires a subsequent nonzero funding settlement with the opposite sign within 24h; zero funding is not a sign reversal.

Primary date-first Brier improvement (baseline minus augmented) −0.00001691; 95% circular seven-date bootstrap interval [−0.00002986,−0.00000599], wholly negative. High-vol coefficient +0.00113, opposite the frozen negative prediction. OOS sign-reversal rates 44.54% low vol and 44.87% high vol.

Independent NumPy/SciPy logistic implementation yielded date-first improvement −0.00000438, 95% interval [−0.00001326,+0.00000521]. Both point estimates are negative; the independent interval crosses zero. No incremental value is established.

Disposition: TEST_COMPLETED_INCONCLUSIVE — NOT ADVANCED. No tuning/reopening.

## Boundaries

No MEXC requests, workflow changes/dispatches, future capture, trading, credentials or external automation changes. Protected 256-panel indices 584–730 were not accessed. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Successor

Prepared bounded fresh-hypothesis task and issue #117.