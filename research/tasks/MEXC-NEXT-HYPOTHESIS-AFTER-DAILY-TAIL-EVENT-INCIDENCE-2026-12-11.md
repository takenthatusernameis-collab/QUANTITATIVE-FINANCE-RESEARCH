# Successor task — fresh MEXC hypothesis discovery and immediate empirical test

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-DAILY-TAIL-EVENT-INCIDENCE-2026-12-11  
**Status:** READY FOR NEXT AGENT  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days from the recorded UTC start, whichever comes first.  
**Data mode:** already-pinned MEXC archive only; no new market-data requests.

## Reconcile first

Read the current README, latest main, experiment registry, both leaderboards, the latest session report and any concurrent work. The previous daily tail-event incidence → forward-RV test is rejected. Do not tune, reverse, or reopen it.

Starting result:
- Baseline date-first QLIKE: -3.070821.
- Augmented date-first QLIKE: -3.000310.
- Baseline-minus-augmented improvement: -0.070510.
- Seven-date bootstrap 95% interval: [-0.088858, -0.054092].
- Augmented log-RMSE 1.7145% worse.
- Disposition: TEST_COMPLETED_REJECT.
- Full result: research/experiments/20261211-daily-tail-event-incidence-forward-rv/RESULTS.md.

The category-classifier parity discrepancy has already been audited in reports/sessions/2026-12-11/2026-12-11T141000Z_classifier-parity-audit.md. Do not repeat this audit absent new classifier code or a new pinned source. The two functions differ on 976/1,167 instruments; do not retrospectively change past labels, cohorts or results.

## Frozen exclusions

Do not repeat, retune, reverse or cosmetically vary any previously tested mechanism, including:
- corrected cross-sectional momentum, reversal, pairs/relative value, Daily MAX, betting-against-beta / low-volatility, Amihud and price-impact proxies;
- turnover surprise, category × quote-group HHI/activity concentration, downside breadth, cross-sectional return dispersion and month-end price pressure;
- HAR-RV, volatility-of-volatility, OHLC/Garman–Klass range estimators, close-location pressure and volatility compression;
- peer-volatility spillover, same-category lagged-return diffusion, price-pressure → future funding, stale-bar catch-up and cross-contract co-exceedance / dependence variants;
- crypto weekend/calendar absolute-return patterns;
- own-contract daily tail-event incidence / threshold-exceedance recurrence as defined in the previous task.

Consult the current README and experiment registry for the full evolving exclusion list. A new lookback, threshold, estimator, sample split or rank transformation is not a genuinely new mechanism.

## Required work

1. Reconcile latest main and all concurrent work. Identify the latest immutable available MEXC input and verify its exact hash before use. Default to the pinned source below.
2. Generate a shortlist of no more than three materially distinct mechanisms supported by already-available, point-in-time-defensible fields. Score each 0–2 on economic plausibility, distinctness from frozen tests, point-in-time field availability, breadth, chronological OOS feasibility and materiality.
3. Review primary literature and repository history. Explain why selected candidates are not renamed variants of prior work. Avoid signals whose publication/availability time cannot be defended.
4. Freeze the selected hypothesis, directional prediction, signal, target/horizon, information cut-off, cohort/readiness, date split and purge, credible baseline, metric, uncertainty procedure and decision thresholds before outcome calculation.
5. Execute at least one new real-data empirical test against a credible baseline. If the first candidate is infeasible, select another shortlisted mechanism and test it. Discovery, literature review, source checks or a preregistration alone do not satisfy the mandatory per-session test.
6. Independently reproduce the principal result through a distinct calculation path. Validate archive, member, coverage and output hashes and check chronology, missing data, leakage and sample readiness.
7. Record TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE. Forecast diagnostics remain forecast-only and must never be ranked or described as trading alpha.
8. Update the experiment registry, human-readable and machine-readable alpha/predictive leaderboards, next-hypothesis priority ranking, concise README summary and timestamped session report. Keep all prior rejected/inconclusive results visible.
9. Prepare one subsequent bounded task only after the actual empirical test and independent reproduction are complete. Do not stack a chain of discovery-only handoffs.

## Data and integrity constraints

Use only the exact pinned MEXC Futures archive unless the current README identifies a newer committed immutable input and its hash:
- Run: 48133793141.
- Artifact: 16212166674.
- ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- Original source commit: 39845f89138f63e844fe29a6de420606a4a2a9e3.
- Raw catalogue: 1,180 perpetual contracts; Trend Quality active cross-margin predicate: 1,167 eligible contracts.

Before parsing, verify the ZIP SHA-256 and full CRC. Retain the exact Trend Quality membership predicate: futureType == 1, positionOpenType in {2,3}, state == 0, apiAllowed is not false, non-empty symbol. Do not silently narrow the universe by asset category, quote/settlement currency, age, liquidity, familiarity or model readiness. Keep membership and model-specific readiness separate. No category classifier may be treated as ground truth; if category is essential to the hypothesis, freeze one explicit implementation and symbol-level mapping before outcomes, and do not rewrite historical experiments.

The current-catalogue survivor cohort is not a historically complete universe. Keep source_acceptance and historical_universe_acceptance NOT_ESTABLISHED. Funding settlement time alone is not predictor availability; the archive's funding publication/availability time remains unresolved. Prefer defensible OHLCV-only predictors unless reliable availability evidence exists.

Preserve ragged histories and all missing timestamps. Never interpolate, forward-fill or bridge missing daily intervals. Do not use any protected separate 256-panel candle indices 584–730.

## Boundaries

No new MEXC or other-venue market-data requests, workflows or dispatches, future capture, schedule/cron or external automation changes. Do not modify the scheduled wake-up automation or prompt. No paper/mock trading, live trading, capital deployment, credentials, proxy/VPN/IP rotation, or access-control workaround. No alternate venue or aggregator substitution.

Do not reopen the prior daily tail-event rejection or any frozen previous experiment. Do not claim a historically complete universe or source acceptance. Do not admit a trading strategy or claim validated alpha without a separate realistic chronological portfolio test net of fees, funding, slippage and constraints.

## Completion

A reproducible empirical result and independent audit are mandatory. Negative or inconclusive results are valid outcomes. Report the exact sample, coverage, metrics, uncertainty, limitations, and whether any validated/promotable trading alpha has actually been established. The default remains: no validated/promotable trading alpha established.
