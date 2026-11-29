# Session report — Cboe market-center volume source screen

- **Session ID:** session-cboe-market-volume-source-screen
- **Timestamp:** 2026-11-29T18:14:00Z
- **Starting main commit:** `0c2ac213f884454aa6e167d528e2afd85702b429`
- **Objective:** Reconcile the current factory state, confirm the daily research KPI, identify a materially different market-structure mechanism, and test whether its official public source is reachable from a GitHub-hosted runner.

## RESEARCH OUTPUT

### Decision

**Cboe historical U.S. equity market-volume data is a promising source lead; technical reachability is VERIFIED, source acceptance is NOT_ESTABLISHED.**

The official Cboe historical market-volume page says its annual CSV files cover all U.S. equity exchanges and trade-reporting facilities (TRFs) from January 2009. Each market center is reported by Tape A/B/C with daily shares, notional value and trade counts. Cboe says the data are based on UTDF and CTS consolidated feeds and are believed reliable but not guaranteed. It asks users citing the data in published reports to credit Cboe.

Official source: [Cboe U.S. Equities Historical Market Volume](https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume).

The current 2026 CSV was inspected through the public page: it has a 14-column header covering date, market participant, tape-level and total shares, notional and trade counts. Its latest visible record is 2026-11-27. This is a sample inspection, not a full parse or acceptance audit.

### GitHub-hosted runner verification

I extended `.github/workflows/runner-network-probe.yml` with the official Cboe landing page and annual CSV URLs for 2009, 2015, 2020 and 2026.

- Workflow update commit: [`9f96feb0c8395e8f33a79a5750f58f1319c0344b`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9f96feb0c8395e8f33a79a5750f58f1319c0344b).
- Exact owner command comment on control PR #15: [comment 7260307234](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15#issuecomment-7260307234), `/qfr-runner-network-probe`.
- Dispatch bridge: [run 46293967171](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46293967171), completed successfully.
- Runner probe: [run 46293977876](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46293977876), completed successfully against exact source SHA `9f96feb0c8395e8f33a79a5750f58f1319c0344b`.
- Cboe landing page: HTTP 200.
- Annual CSV endpoints for 2009, 2015, 2020 and 2026: HTTP 200 each.
- Required GitHub endpoint failures: zero.

This proves bounded endpoint reachability from the runner only. The probe did not download, parse, hash or validate the annual CSV contents. The older-year URLs therefore remain reachability evidence, not schema or coverage acceptance.

### Candidate research mechanism — NOT ADMITTED

A materially different candidate is whether changes in aggregate market-center structure contain information about subsequent broad-market volatility:

- TRF share of total notional activity;
- Herfindahl concentration of notional activity across market centers;
- concentration among exchange market centers separately from TRFs;
- changes in those measures, conditioned on overall market turnover.

A possible falsifiable forecast question is whether unusual increases in off-exchange notional share or market-center concentration predict next-five-session broad-market realized variance beyond a HAR-RV baseline and total turnover.

This is a discovery lead only. No hypothesis ID, preregistration, timebox, model, empirical-result inspection, backtest or strategy ranking was created.

### Literature and novelty screen

The initial literature screen confirms a plausible mechanism but also shows that the sign is not settled:

- Hatheway, Kwan and Zheng (2017), [An Empirical Analysis of Market Segmentation on U.S. Equity Markets](https://doi.org/10.1017/S0022109017000849), report that dark-venue segmentation can damage overall market quality, with important exceptions.
- Baldauf and Mollner (2020), [Trading in Fragmented Markets](https://doi.org/10.1017/S0022109020000336), show theoretically that fragmentation's effects depend on the balance between lower fees and greater adverse-selection/arbitrage effects.
- Boneva, Linton and Vogt (2016), [The effect of fragmentation in trading on market quality in the UK equity market](https://doi.org/10.1002/jae.2438), find different volatility effects for dark trading and visible fragmentation.
- Haslag and Ringgenberg (2023), [The Demise of the NYSE and Nasdaq: Market Quality in the Age of Market Fragmentation](https://doi.org/10.1017/S0022109022001431), study how exchange competition relates to market quality and its distribution across stocks.

These studies concern market quality, fragmentation and volatility, often contemporaneously or at the security level. The initial search did not establish the exact proposed aggregate daily predictive specification as novel; that is not proof of novelty. A deeper review is required before admission. The conflicting findings also mean the forecast direction and falsification criteria must be justified and frozen rather than selected after observing results.

## HYPOTHESES / RANKING

- The completed BGCR repo-rate dispersion hypothesis remains CLOSED — REJECTED under its frozen specification.
- The CFTC FCM capital-buffer candidate remains IDEA — NOT ADMITTED / source acceptance NOT_ACCEPTED.
- CFTC TFF was considered in the earlier wake-up and remains a less attractive immediate path because of backcast historical trader classifications, publication disruptions and the announced move toward semiweekly reporting.
- The Cboe market-center structure idea is an unadmitted source lead only. No strategy is ranked.

## DAILY KPI

**MET for 2026-11-29 UTC** by the completed, preregistered BGCR real-data backtest, [run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), already closed as REJECTED under its frozen criteria. The Cboe connectivity probe is not a backtest and does not add to the KPI. No duplicate or cosmetic experiment was run.

## CHANGED

- Updated `.github/workflows/runner-network-probe.yml` to test the official Cboe landing page and four cross-era annual CSV endpoints.
- Commit: [`9f96feb0c8395e8f33a79a5750f58f1319c0344b`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9f96feb0c8395e8f33a79a5750f58f1319c0344b).
- No raw market data, credentials or paid data were used or committed.
- No research admission, model, strategy, holdout or scientific gate was changed.

## VERIFIED / UNVERIFIED

**VERIFIED**
- Current mainline head before this report was `9f96feb0c8395e8f33a79a5750f58f1319c0344b`.
- Control PR #15 remains the open draft dispatch surface.
- Runner dispatch and probe completed successfully.
- Cboe landing page and four annual archive URLs returned HTTP 200 from the GitHub-hosted runner.
- The official Cboe page documents the dataset's stated scope, fields, history start and reliability caveat.
- The 2026 CSV sample exposes the expected date, market-center, tape and aggregate fields.

**NOT ESTABLISHED**
- Full annual-file parsing, row counts, file hashes, schema stability and cross-year header changes.
- Duplicate `(Day, Market Participant)` keys, date coverage, row-level tape-to-total arithmetic and market-center taxonomy continuity.
- Exact daily publication time, historical revision policy or immutable point-in-time vintages.
- Accepted overlap and alignment with an independently accepted market-return target.
- Predictive novelty, out-of-sample forecast value, economic causality or a tradable edge.

## RESEARCH VS. OPERATIONS

This session produced a new, source-grounded market-structure research lead and verified that its official historical archive is reachable from the repository's actual GitHub-hosted runner. It did not produce new empirical market-performance evidence. The workflow change is a small, directly relevant source-discovery aid, not a research result.

## NEXT

If the candidate remains valuable after the deeper novelty review, build a bounded read-only source preflight that downloads the annual files from 2009 through 2026 on a GitHub-hosted runner and persists only a metadata manifest. Validate headers and schema changes, dates, duplicate keys, numeric fields, tape-to-total identities, daily participant counts, TRF classification and overlap with the target series. Separately establish the archive's publication timing and revision/vintage policy. Keep the candidate unadmitted until these gates pass; do not start a recurring capture or model merely because the endpoint is reachable.


## FINAL REPOSITORY VALIDATION

- Session report created at commit `9b170be6836b91791965157b32bcc60b8c0b463c`.
- README latest-session pointer updated in [commit `7cfe7c9ac57712fed41fe8efc3b7fd19dae5e794`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/7cfe7c9ac57712fed41fe8efc3b7fd19dae5e794).
- Final admission guard: [run 46294396328](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46294396328), completed successfully against exact main SHA `7cfe7c9ac57712fed41fe8efc3b7fd19dae5e794`.
- The guard ran 116 deterministic tests; all executed tests passed, with 4 skipped because optional task-specific dependencies were not installed in the general guard environment.
- Control PR #15 remains open and draft. No other open PRs or issues were found.
- No active Actions runs remained at final reconciliation.


## ADDITIONAL SAFETY RECONCILIATION — CLOSED BGCR PATH RETIRED

A cross-check against the README's explicit retirement rule found that the BGCR hypothesis was already CLOSED — REJECTED, but its normal control-PR command and dispatchable workflow still existed. This was a real execution-safety inconsistency.

Corrective change, committed atomically to `main`:

- Removed `/qfr-run-bgcr-repo-dispersion` from the control-PR listener's exact command condition and target mapping.
- Deleted `.github/workflows/bgcr-repo-dispersion-equity-vol.yml`, so the closed specification is no longer normally or manually dispatchable through that workflow.
- Removed the command from the README's active command table.
- Preserved the BGCR implementation, preregistration, regression suite, result manifest and prior reports for audit.
- Replaced the old positive dispatch test with a regression test asserting that the closed hypothesis has no dispatch path.
- Updated PR #15's description to list all eight remaining active commands and explicitly document the retired BGCR path.

Atomic retirement commit: [`01626098c5a5f8d2e8498f7288f6dcb03038a1f4`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/01626098c5a5f8d2e8498f7288f6dcb03038a1f4).

Validation: [admission-guard run 46294760509](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46294760509) passed against exact commit `01626098c5a5f8d2e8498f7288f6dcb03038a1f4`. The guard reported `RESEARCH_ADMISSION_GUARD=PASS`; all 116 tests completed successfully, with 4 optional-dependency skips. The new `test_closed_hypothesis_has_no_dispatch_path` passed.

PR #15 description was synchronized at [the still-open draft PR](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15); it remains unmerged and in draft.

This correction does not change the historical BGCR result or authorize a replication. It only removes an execution route that should have been retired when the hypothesis closed.
