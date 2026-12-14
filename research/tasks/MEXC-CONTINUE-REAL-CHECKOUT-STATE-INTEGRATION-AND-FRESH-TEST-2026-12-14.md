# Successor task — genuine checkout, canonical state integration and next empirical test

**Continuation of:** issue #133 (open; current validator/checkout blocker).  
**Difficulty:** HIGH. **Maximum three substantive cycles or three calendar days.**  
**Mode:** pinned MEXC offline evidence only.

## Completed in the preceding session

### Pinned source recovery and integrity

- Downloaded the exact GitHub Actions artifact 16212166674 from run 48133793141.
- Exact ZIP SHA-256 verified: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- ZIP CRC passed.
- Rebuilt the exact 1,167 active cross-margin perpetual cohort from 1,180 catalogue records.
- Independently verified all 1,167 eligible candle-member and 1,167 eligible funding-member SHA-256 values.
- Active cohort coverage: 619,271 candle rows and 1,808,234 funding rows.
- Preserved all categories/denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows.

### Issue #126 portfolio evidence

The full raw-to-signal-to-portfolio standard-library reproduction already committed in `research/experiments/20261214-idiosyncratic-volatility-ls-validation/` resolves the earlier typeLabel 2 sleeve discrepancy:

- Rebuilt 1,147 signal series, 106 typeLabel 0 blocks and 52 typeLabel 2 blocks.
- Reproduced typeLabel 2 mean no-funding net spread −0.3439572% per block and typeLabel 0 −1.2597095%.
- Reproduced the 52-common-date equal-sleeve mean −0.7875815% no-funding and −0.8012905% observed-funding sensitivity.
- All 158 block accounting records reconciled to 4.17e−17 maximum absolute discrepancy.
- The frozen portfolio disposition remains TEST_COMPLETED_INCONCLUSIVE; it is not alpha.

Issue #126 remains open pending canonical state integration and exact validator execution.

### New operational/source-coverage test

A separate pre-outcome diagnostic was frozen at commit `496bc3622f9ec32d295508d61dc08b9bb3e16678` and completed:

- Current openingTime present: 870 contracts; mean 255.37 and median 174 validated daily bars.
- OpeningTime absent: 297 contracts; mean 1,337.02 and median 1,311 bars.
- Four mixed raw typeLabel × quoteCoin strata contain 1,139 contracts.
- Stratum-weighted mean difference (known minus unknown): −764.364 rows.
- 10,000 within-stratum permutations: two-sided p=0.00009999.
- Primary 95% stratified bootstrap interval: [−809.05, −717.97] rows; independent pandas/NumPy interval [−808.95, −719.39].
- Disposition: TEST_COMPLETED_ADVANCE as an operational/source-coverage diagnostic only, not a forecast, causal claim or alpha.

Artifacts:
- `research/experiments/20261214-opening-time-history-coverage/PREREGISTRATION.md`
- `RESULTS.md`
- `INDEPENDENT_REPRODUCTION.md`
- `analyze.py`

Do not infer that openingTime is a complete listing timestamp or that candle inception is listing. Do not exclude contracts or change historical eligibility based on this diagnostic.

## Mandatory first priority: genuine checkout and exact validator

1. Obtain a genuine Git checkout of current `main` at its exact HEAD in an approved network-enabled environment.
2. Run the exact `python research/validate_research_state.py` from that checkout; record exact commit SHA, interpreter version and complete output.
3. Do not call connector file snapshots or a reconstructed directory a checkout.
4. If DNS/transport fails, record the exact error, do not claim validator success, and keep #126/#133 open. Do not weaken assertions or use proxy/VPN/IP rotation.

## Canonical state integration

After a genuine checkout is available:

1. Reconcile issues #126–#133 and current main before writes. Close duplicate/stale issues only when their actual acceptance conditions are satisfied; do not close #126 or #133 while validator/state gates remain incomplete.
2. Integrate the idiosyncratic-volatility long/short portfolio as TEST_COMPLETED_INCONCLUSIVE in the experiment registry and relevant human/machine research boards. Keep it explicitly separate from validated strategy alpha; alpha board must continue to say NO_VALIDATED_OR_PROMOTABLE_TRADING_ALPHA_ESTABLISHED.
3. Add the opening-time history diagnostic to an operational/source-coverage record or board, not the predictive mechanism leaderboard or alpha leaderboard. Preserve its claim class as operational/source coverage only.
4. Reconcile the latest overall experiment ID, latest predictive-test ID, canonical successor issue and task paths across README, registry, human/machine boards, scorecard and validator. Do not force the operational diagnostic to become a predictive-board entry.
5. Run deterministic tests and the exact validator after integration. Fetch/read back every changed file from post-commit main.

## Mandatory next empirical test

The opening-time coverage diagnostic is complete and must not be repeated. The preceding raw typeLabel 0 → typeLabel 2 lead-lag test is also rejected and must not be reopened. Screen at most three genuinely distinct mechanisms using only the pinned archive. Exclude every mechanism family listed in issue #133, including volatility/HAR, volume/activity, idiosyncratic volatility, intraday body, calendar, beta, momentum/reversal, pairs, funding events and current-snapshot contract metadata.

Quantify point-in-time availability, model readiness, independent units, missingness, design rank/leverage, dependence and attainable uncertainty before outcome inspection. Freeze the selected test before outcomes. Execute one falsifiable test against a credible baseline and independently reproduce it from the pinned raw archive. If a distinct predictive mechanism is not supportable, use a clearly labelled operational/source-quality hypothesis rather than relabelling a cosmetic strategy variant. Do not promote operational evidence to prediction or alpha.

## Source and protected boundaries

Use only run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Final handoff

Only after the exact validator and canonical state integration pass:
- close #126 and #133 only if their full acceptance conditions are met;
- create one bounded successor task/issue;
- update the canonical successor pointers in README, boards and validator;
- run the validator again after pointer changes and verify post-commit main.

If checkout remains blocked, leave the acceptance issues open, document the blocker and create only a continuation task that preserves the current canonical pointer.