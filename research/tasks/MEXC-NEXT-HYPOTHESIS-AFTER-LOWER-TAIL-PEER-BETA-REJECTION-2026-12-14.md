# Successor task — finish validator/state integration and execute a fresh MEXC test

**Parent:** issue #129 (lower-tail peer-beta test completed; validator/checkout gate remains blocked).  
**Difficulty:** HIGH. **Maximum four substantive cycles or five calendar days, whichever comes first.**  
**Frozen window:** start 2026-12-14 13:45 UTC; hard deadline 2026-12-19 13:45 UTC.  
**Mode:** pinned MEXC offline evidence only.

## Starting state

The latest experiment is [lower-tail peer beta → five-session forward downside semivariance](../experiments/20261214-lower-tail-peer-beta-forward-downside-semi/RESULTS.md), **TEST_COMPLETED_REJECT**. The augmented per-symbol model materially worsened date-first OOS QLIKE and was highly unstable; one symbol (STRK_USDC) contributed 99.77% of augmented total QLIKE. The test is forecast-only and model-ready coverage was 404 symbols, all raw typeLabel 0. Do not tune, re-window, trim outliers, reverse or reopen it.

The independent standard-library/NumPy reproduction matched 404 model-ready symbols, 249,162 training rows, 136,148 OOS rows, 337 OOS dates and the daily QLIKE series within 6.4e-8. The 1,167 active cross-margin candle member hashes matched the pinned coverage manifest.

## Mandatory first priority: real-checkout validator and #126 integration

1. Obtain a genuine Git checkout of current `main` at its exact HEAD; do not call a reconstructed API file snapshot a checkout.
2. Run the exact current-main `python research/validate_research_state.py` from that checkout and record commit SHA, interpreter version and complete output.
3. Reconcile issues #126–#129, the portfolio independent signal reconstruction, current registry, human/machine boards, scorecard, README and validator expectations.
4. Close #126 only if the raw-to-signal-to-portfolio reproduction, deterministic checks, canonical state integration and exact validator all pass. Otherwise keep #126 open and record the precise missing postcondition. Do not weaken validator assertions to obtain a pass.
5. Update or close stale #127/#128/#129 only when their actual acceptance conditions are satisfied; retain an explicit blocker where they are not.

If a genuine checkout remains unavailable, document the exact network/transport failure, do not claim validator success, and keep #126 open. A locally reconstructed file bundle may be used for diagnostics only and must be labelled as such.

## Mandatory new empirical test

After the validator/state attempt, screen at most three genuinely distinct mechanisms using only the pinned archive. Exclude all previously tested or frozen mechanisms, including lower-tail peer beta, activity persistence, volume surprise/HHI/Amihud, idiosyncratic volatility and its portfolio, intraday body, HAR/volatility memory, tail-event incidence, downside breadth, ordinary correlation/commonality, linear/low beta, momentum/reversal, pair construction, drawdown, volatility-spell duration, path choppiness, volatility-of-volatility, Parkinson range, signed-return asymmetry, wick/close-location pressure, open-gap, funding-response/sign-reversal/interval-normalization, and all current-snapshot MEXC contract-metadata calibration tests.

For the selected candidate:
- document the economic channel and nearest prior experiments;
- verify point-in-time availability and model-specific readiness;
- quantify independent units, missingness, rank/leverage and attainable uncertainty before outcome inspection;
- commit a pre-outcome freeze before computing the outcome metric;
- execute one new falsifiable test against a credible baseline;
- independently reproduce it from the pinned raw archive with a materially separate implementation;
- conclude TEST_COMPLETED_ADVANCE / REJECT / INCONCLUSIVE honestly.

## Required repository integration

Update the experiment registry, predictive/operational boards, alpha board without forecast promotion, research-efficiency scorecard, README, validator expectations/tests and successor pointers. Run deterministic tests and the validator after integration when a real checkout is available. Fetch/read back every changed file from post-commit `main`. Create one bounded successor task and issue only after the empirical test and independent audit.

## Protected source and research boundaries

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.


**Process caveat for the previous test:** a preliminary implementation using pandas default fill behavior was discarded after code review; the strict adjacent-day final run was recomputed afterward. Because preliminary outcomes had been seen before that implementation correction, the final result is exploratory rather than fully confirmatory. Do not treat it as an untouched confirmatory test.
