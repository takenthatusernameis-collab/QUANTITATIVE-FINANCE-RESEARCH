# Session report — genuine-checkout blocker, source-coverage diagnostic and handoff

**Date:** 2026-12-14 UTC  
**Continuation:** issue #133  
**Successor continuation:** issue #134

## Execution summary

The exact pinned GitHub Actions artifact was downloaded without any new MEXC request:

- Run 48133793141; artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- ZIP CRC: PASS.
- Exact 1,167 active cross-margin cohort reconstructed from 1,180 catalogue records.
- 1,167/1,167 eligible candle member hashes and 1,167/1,167 eligible funding member hashes verified.
- Active cohort coverage: 619,271 candle rows and 1,808,234 funding rows.

## #126 reconciliation

The existing independent raw-to-signal-to-portfolio audit resolves the typeLabel 2 sleeve discrepancy:

- 1,147 signal series; 106 typeLabel 0 blocks; 52 typeLabel 2 blocks.
- typeLabel 0 mean no-funding net spread: −1.2597095% per block.
- typeLabel 2 mean no-funding net spread: −0.3439572% per block.
- 52-common-date equal-sleeve mean: −0.7875815% no-funding; −0.8012905% observed-funding sensitivity.
- All 158 block accounting records reconciled to 4.17e−17 maximum absolute discrepancy.

Disposition remains TEST_COMPLETED_INCONCLUSIVE. Issue #126 remains open pending canonical state integration and exact validator execution.

## New operational/source-coverage diagnostic

A pre-outcome freeze was committed before outcome calculation at `496bc3622f9ec32d295508d61dc08b9bb3e16678`.

- OpeningTime present: 870 contracts; mean 255.37 and median 174 validated daily bars.
- OpeningTime absent: 297 contracts; mean 1,337.02 and median 1,311 bars.
- Four mixed raw typeLabel × quoteCoin strata: 1,139 contracts.
- Stratum-weighted mean difference (known minus unknown): −764.364 rows.
- 10,000 within-stratum permutations: two-sided p=0.00009999.
- Primary 95% stratified bootstrap interval: [−809.05, −717.97] rows.
- Independent pandas/NumPy interval: [−808.95, −719.39] rows.

Disposition: TEST_COMPLETED_ADVANCE as an operational/source-coverage diagnostic only. This does not establish historical listing age, complete delisting history, forecasting ability, causality or trading alpha. No cohort exclusion or source acceptance change is authorized.

Artifacts:
- `research/experiments/20261214-opening-time-history-coverage/PREREGISTRATION.md`
- `RESULTS.md`
- `INDEPENDENT_REPRODUCTION.md`
- `analyze.py`

## Genuine checkout / validator blocker

Attempted:
`git clone --depth 1 https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git /tmp/qfr-main`

Exact failure:
`fatal: unable to access 'https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git/': Could not resolve host: github.com`

The current validator source was fetched through the GitHub connector, but the exact `python research/validate_research_state.py` was NOT executed. A connector file snapshot is not a genuine checkout. No validator pass is claimed. No assertions were weakened.

## Successor

Created issue #134 and task:
`research/tasks/MEXC-CONTINUE-REAL-CHECKOUT-STATE-INTEGRATION-AND-FRESH-TEST-2026-12-14.md`.

Issue #133 was updated with this partial-completion evidence and remains open. Issue #126 remains open. Canonical registry/board/README/validator pointers were deliberately not changed while the genuine-checkout validator gate remains blocked.

## Boundaries preserved

No new MEXC requests, workflow edits/dispatches, protected indices 584–730, future capture, trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
