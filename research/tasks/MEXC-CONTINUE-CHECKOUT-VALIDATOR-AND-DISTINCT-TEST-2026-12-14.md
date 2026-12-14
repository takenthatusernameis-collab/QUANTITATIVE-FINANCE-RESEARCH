# Continuation task — obtain genuine checkout, complete #126 state integration, and finish a distinct empirical test

**Parent:** issue #130 remains open; this is a bounded continuation, not a declaration that #130 is complete.  
**Actual prior attempt:** 2026-12-14T14:34:21Z.  
**Frozen parent window:** 2026-12-14T13:45:00Z through 2026-12-19T13:45:00Z.  
**Difficulty:** HIGH. Maximum three additional substantive cycles or until the parent deadline, whichever comes first.  
**Mode:** pinned MEXC offline evidence only.

## 1. Genuine checkout and validator — first priority
The prior attempt's shallow clone failed because the execution environment could not resolve github.com or raw.githubusercontent.com. GitHub connector file reads are not a Git checkout. Do not claim otherwise.

Obtain an approved network-enabled environment with a genuine checkout of exact current main. Record:
- exact HEAD SHA;
- git status and branch;
- Python interpreter version;
- exact command `python research/validate_research_state.py`;
- complete stdout/stderr and exit code.

Do not edit validator expectations to force a pass. If a genuine checkout remains unavailable, document the exact failure and leave #126 open.

## 2. Finish issue #126 only on evidence
The latest #126 owner update says the independent raw-to-signal-to-portfolio reproduction now reconciles:
- exact 1,167-contract cohort and 1,167/1,167 candle/funding member hashes;
- 1,147 signal series;
- 106 typeLabel 0 and 52 typeLabel 2 blocks;
- typeLabel 2 no-funding mean -0.3439572% per block;
- typeLabel 0 mean -1.2597095%;
- 52-common-date equal-sleeve mean -0.7875815% no-funding and -0.8012905% observed-funding sensitivity;
- all 158 block accounting records, max absolute discrepancy 4.17e-17.

Re-read the committed independent reproduction, portfolio outputs, registry, both boards, scorecard, README and validator. Complete canonical integration without changing the frozen signal, sleeve rules, dates, costs or results. Run deterministic tests and the exact validator in the genuine checkout. Close #126 only after every required postcondition passes; otherwise keep it open and state the exact blocker. Forecast-only evidence must not be promoted to strategy alpha.

## 3. Mandatory new empirical test
The previous candidate screen did not produce an admitted hypothesis and did not calculate outcomes. The mandatory test is therefore still outstanding.

Screen at most three genuinely distinct mechanisms using only the pinned archive. Exclude all mechanisms in issue #130 and the parent task, including lower-tail peer beta, idiosyncratic volatility and its portfolio, intraday body, funding response/sign/interval normalization, volume/activity, momentum/reversal, correlation/commonality, candle geometry, open-gap, tail-event incidence, volatility memory, range estimators, calendar effects, and current-snapshot contract metadata.

The prior session screened and did NOT admit:
- funding-settlement cadence instability -> future RV (event-time/availability and funding-overlap problem);
- cross-sectional kurtosis -> future downside semivariance (too close to skewness/tail-shape work);
- zero-volume run clustering -> future RV (activity-persistence/volume overlap).

Do not recycle those without a materially different economic mechanism and a documented reason the prior objection is resolved. Before outcomes:
- state mechanism, prediction, predictor/target/horizon, point-in-time cutoff, exact cohort/readiness, baseline and metric;
- quantify independent units, missingness, rank/leverage, dependence and attainable uncertainty/MDE;
- commit the freeze before calculating the relevant outcome metric.

Execute one new test against a credible baseline and independently reproduce it using a materially separate implementation. Report TEST_COMPLETED_ADVANCE / REJECT / INCONCLUSIVE honestly. If no candidate survives, do not fabricate one; document the failed admission gates and the unresolved mandatory-test requirement.

## 4. Canonical integration and handoff
Update registry, predictive/operational boards, alpha board without forecast promotion, research-efficiency scorecard, README, validator expectations/tests and successor pointers only after the empirical test and independent audit. Run deterministic tests and the validator. Fetch/read back every changed file from post-commit main.

Prepare one bounded successor task/issue only after the empirical test and independent audit. Keep issue #130 open until the parent task's full requirements are met; do not close or duplicate it prematurely.

## 5. Frozen source and prohibitions
Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256:
`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
