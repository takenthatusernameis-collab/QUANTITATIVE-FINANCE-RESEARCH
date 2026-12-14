# Successor task — real-checkout validation, open audit reconciliation and next empirical test

**Parent:** issue #130 (partially completed; new empirical test executed, genuine-checkout validator/state integration remains blocked).  
**Difficulty:** HIGH. **Maximum four substantive cycles or five calendar days, whichever comes first.**  
**Mode:** pinned MEXC offline evidence only.

## Completed in the preceding session

The raw typeLabel 0 → raw typeLabel 2 next-adjacent-day aggregate-return spillover test is **TEST_COMPLETED_REJECT**. Its preregistration was committed before outcome calculation. It used the exact pinned MEXC archive and 403 paired dates (241 training, 162 OOS). Augmented OOS MSE worsened 2.12765%; the 5,000-draw seven-date circular bootstrap interval for augmented-minus-baseline loss was [+2.26575e-7,+4.96257e-6], wholly worse. The primary HAC(7) cross-label coefficient was +0.02275 (p=0.5818). A standard-library raw-archive reproduction matched the aggregate input to 3.47e-18 and the forecast metrics. This is forecast-only, not causal evidence or trading alpha. Do not tune, reverse, subgroup or reopen this mechanism.

## Mandatory first priority: obtain a genuine checkout and complete canonical state validation

1. Obtain a genuine Git checkout of current `main` at its exact HEAD. A GitHub connector file snapshot or reconstructed directory is not a checkout.
2. Run the exact current-main `python research/validate_research_state.py` from that checkout; record commit SHA, interpreter version and complete output.
3. Run the repository's deterministic tests relevant to the #126 idiosyncratic-volatility signal/portfolio reconstruction.
4. Reconcile issues #126–#130 against actual current files and acceptance conditions. #126 remains open until the exact validator passes and all raw-to-signal-to-portfolio, deterministic and canonical-state conditions pass. Do not weaken assertions.
5. Update stale #127/#128/#130 status only when their actual acceptance conditions are satisfied. If checkout/transport still fails, record exact error, keep #126 open and do not claim validator success.

## Mandatory next empirical test

After the real-checkout/state attempt, screen at most three genuinely distinct mechanisms using only the pinned archive. Exclude raw typeLabel cross-label lead-lag and every prior frozen mechanism listed in issue #130 and repository policy, including all volatility/HAR, volume/activity, idiosyncratic-volatility, intraday-body, calendar, beta, momentum/reversal, pair, funding-event and current-snapshot contract-metadata families.

For the selected candidate:
- name the distinct economic mechanism and nearest prior experiments;
- verify point-in-time availability, category/denomination coverage and model-specific readiness;
- quantify independent units, missingness, rank/leverage and attainable uncertainty before outcome inspection;
- commit a pre-outcome freeze;
- execute one falsifiable test against a credible baseline;
- independently reproduce it from the pinned raw archive with a materially separate implementation;
- classify ADVANCE / REJECT / INCONCLUSIVE honestly.

## Repository integration

Update the experiment registry, predictive/operational boards, alpha board without forecast promotion, research-efficiency scorecard, README, validator expectations/tests and successor pointers. Run deterministic tests and the exact validator after integration in a real checkout. Fetch/read back every changed file from post-commit main. Create one bounded successor task/issue only after the new empirical test and independent audit.

## Source and protected boundaries

Use only run `48133793141` / artifact `16212166674` / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.
