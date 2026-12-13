# Session report — 2026-12-13 cross-category feasibility and indexOrigin breadth test

**Session start:** 2026-12-13T10:21:01Z. **Terminal wait:** 19 successive 20-second waits (at least 6m20s total).  
**Parent assignment:** issue #117. **Disposition:** completed with one infeasible candidate and one TEST_COMPLETED_INCONCLUSIVE empirical test.  
**Successor:** issue #118.

## Repository reconciliation

The current README, latest main, issue #117, experiment registry, exclusions, alpha-ranking policy, human/machine leaderboards and existing research artifacts were reconciled. The current pinned MEXC artifact was downloaded through the authorized GitHub Actions artifact connector. No MEXC endpoint was contacted.

Archive SHA-256 verified as eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; ZIP CRC passed.

## Candidate 1 — cross-category typeLabel-0 shock to typeLabel-2 variance

The candidate was frozen before feasibility inspection. It was INFEASIBLE under its preregistered training requirement: 404 eligible typeLabel=2 contracts existed, but only two had any candle history before 2024-01-01 and none met the minimum 100 training observations. No model was fitted and no target outcomes were calculated. The sample threshold was not weakened.

## Candidate 2 — indexOrigin breadth association

The second candidate was frozen on GitHub before calculating the residual-volatility outcome. It tested whether the number of distinct non-empty indexOrigin tokens in the 2026-12-08 MEXC snapshot is associated with 30-session leave-one-out market-adjusted residual variance.

Exact active cross-margin membership was 1,167/1,180. All 1,167 selected candle-member hashes matched coverage.csv. 1,100 symbols had 30 consecutive validated returns from 2026-11-08 through 2026-12-07; 67 failed this model-specific window. All categories, quote denominations and settlement denominations were retained in the audit.

Primary coefficient was −0.139024. Adjusted R² moved 0.036786 to 0.037437. The 5,000-draw within-typeLabel × quoteCoin permutation p-value was 0.21196. The full-sample HC3 standard error was not estimable because the singleton raw typeLabel=3 observation had leverage 1.0. A separate pandas/Statsmodels sensitivity excluding that single observation (n=1,099) reproduced the coefficient and yielded HC3 95% CI [−0.335866,+0.057817], crossing zero; its permutation p-value was 0.21676.

Disposition: **TEST_COMPLETED_INCONCLUSIVE**. The point estimate is directionally negative but not statistically resolved. The field is a current snapshot; this is a near-contemporaneous descriptive association, not a historical point-in-time forecast, causal claim or trading strategy.

## Reproduction and tests

The primary local NumPy path and a materially separate pandas/Statsmodels implementation independently rebuilt the archive, verified the 1,167 candle-member hashes and reproduced the coefficient to <1e-10. Three local deterministic checks passed for archive integrity, sample/result invariants and independent reproduction. The committed GitHub runner was not executed in GitHub Actions; no CI result is claimed.

## Repository changes

- Added immutable pre-outcome freezes for both candidates.
- Added results, decision, machine-readable output, primary and independent runners, and deterministic test source.
- Updated the experiment registry, human alpha/predictive leaderboard and machine-readable alpha/priority board.
- Updated the predictive leaderboard's successor pointer.
- Closed issue #117 as completed.
- Created issue #118 with a MEDIUM, four-cycle/five-day successor task.
- README updated with the complete result and handoff.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

No new market-data requests, workflow edits/dispatches, future capture, trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes occurred. Protected separate 256-panel indices 584–730 were not accessed.

Successor timebox: issue #118 starts 2026-12-13T10:34:19Z and expires 2026-12-18T10:34:19Z; MEDIUM difficulty, maximum four substantive cycles.
