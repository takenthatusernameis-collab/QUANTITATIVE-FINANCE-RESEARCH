# Candidate decision and session disposition — 2026-12-13

## Shortlist

| Candidate | Plausibility | Distinctness | Point-in-time field | Breadth | Measurement/OOS feasibility | Materiality | Total / 12 | Disposition |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Reported indexOrigin token breadth → market-adjusted residual RV30 | 2 | 2 | 1 | 2 | 2 | 1 | 10 | Tested; INCONCLUSIVE |
| Current zero-fee designation → trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | 10 | Not selected; direct fee-rate overlap and current-snapshot limitation |
| createTime-to-openingTime delay → early-life RV | 1 | 1 | 1 | 2 | 1 | 1 | 7 | Not selected; too close to prior contract-age maturation |

Scores are research-priority judgments, not probabilities or alpha estimates.

## First candidate feasibility failure

The frozen typeLabel=0 aggregate shock → typeLabel=2 equity variance candidate was infeasible before outcomes. There were 404 eligible typeLabel=2 contracts, but only two had any bars before 2024-01-01 and none met the >=100 training-observation rule. No model was fitted and no target outcomes were computed. The threshold was not weakened.

## Tested candidate

The indexOrigin breadth association was frozen on GitHub before computing its residual-volatility outcome. It completed with TEST_COMPLETED_INCONCLUSIVE; see [results](RESULTS.md) and [independent reproduction](INDEPENDENT_REPRODUCTION.md). The full-sample HC3 limitation caused by a singleton typeLabel=3 stratum and the reduced-sample sensitivity are explicitly disclosed.

No prior hypothesis was reopened. No new market-data requests, workflow changes/dispatches, future capture, trading, credentials, schedule/cron or external automation changes occurred.
