# Session report — JOLTS source-route reconciliation

- Session start: `2026-12-02T19:12:20Z`
- Starting `main`: `12aeb8dac34691e78964f49ebfd123092b885d7c`
- Objective: decide whether the README's proposed second JOLTS source-only preflight is justified, reconcile the daily research KPI, and commit the resulting next-wake-up decision.

## Executive decision

**Do not open another LOW, two-cycle JOLTS source-only preflight.** The existing runner investigation already exercised the production archive, primary flat-file host, alternate download host, public API and monitoring-host archive. No reproducible, runner-accessible first-release industry panel was established. Repeating the same route would violate the repository's two-failure stop rule and spend cycles without a changed source condition.

The candidate `QFR-2026-11-28-JOLTS-LABOR-DISPERSION-MARKET-VOL-01` remains **IDEA — NOT ADMITTED**. Its exact BLS archive route is parked/closed for now. This is a source-feasibility decision, not a performance NO-GO. No hypothesis timebox, preregistration, model, backtest, ranking or trading claim was created.

## Evidence reconciled

The prior cross-era runner screen is preserved in [the 2026-11-28 session report](../2026-11-28/2026-11-28T222354Z_session-jolts-source-screen.md) and its four bounded probes:

- [#46196963758](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46196963758): production BLS archive, HTML and PDF endpoints returned HTTP 403.
- [#46197208795](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197208795): production archive and primary flat-file host remained HTTP 403; an unrelated unauthenticated GitHub API 403 also caused a false platform failure.
- [#46197413448](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197413448): optionalizing that unrelated GitHub API check removed the false failure; BLS archive and primary flat-file access remained blocked.
- [#46197601658](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197601658): the alternate download host exposed metadata only; the public API returned only two total-private series with 33 current-vintage observations through 2026-M09; the monitoring-host index listed 2004–2019 but tested dated release objects returned 404/500.

The official [BLS archived JOLTS index](https://www.bls.gov/bls/news-release/jolts.htm) currently lists monthly releases from 2004 through 2026, but explicitly cautions that archived release data may have been revised in subsequent releases. The [JOLTS presentation methodology](https://www.bls.gov/opub/hom/jlt/presentation.htm) establishes a 10:00 a.m. Eastern publication time and explains that JOLTS produces preliminary and final estimates, with the final estimate revising the preliminary estimate. The [December 2025 release](https://www.bls.gov/news.release/archives/jolts_02052026.htm) explicitly shows November revisions and annual updates. The publication-time rule is useful, but it does not repair the missing runner-accessible first-release feature panel.

No current-vintage LABSTAT/API series may be relabelled as first-release data. A materially new official archive endpoint or an authoritative first-release/version history would be required before reconsideration. If the information source or feature definition changes materially, create a new candidate identity and timebox.

## Daily real-data backtest KPI

The 2026-12-02 minimum was already met by [CFTC TFF top-four breadth → VIX run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). This was a real-data forecast backtest, not a source-only screen:

- 498 eligible forecasts: 297 train / 99 validation / 100 test, with two purged boundary observations.
- Validation RMSE improvement: +0.6946%; test: +0.01045%.
- Standardized breadth coefficient: -0.03167.
- Paired test-loss bootstrap 95% interval: [-0.00780, +0.01310].
- Frozen disposition: **REJECTED**; evidence tier PROVISIONAL.

The independently recomputed metrics and bootstrap are preserved in [independent_audit.json](../../generated/cftc-tff-top4-breadth-vix-rv/46780148747/independent_audit.json). The negative result counts toward the daily research minimum; it does not support a trading claim. No duplicate run was needed.

## Repository and concurrency check

At the start of this session, `main` was `12aeb8dac34691e78964f49ebfd123092b885d7c`, the active queue contained no active workstreams, no Actions runs were queued or running, and draft control PR [#15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15) remained the only open PR. The latest mainline admission guard, [#46911393450](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46911393450), completed successfully.

## Next wake-up

Conduct fresh hypothesis discovery in a materially different data domain. Do not reopen the exhausted JOLTS archive route, substitute current-vintage data, or rerun closed specifications. First assess novelty and source feasibility; create a timeboxed task only if a genuinely new, executable route exists. No new daily backtest is claimed for this reconciliation session.

No live orders, capital deployment, paid data, new credentials or permission changes occurred.
