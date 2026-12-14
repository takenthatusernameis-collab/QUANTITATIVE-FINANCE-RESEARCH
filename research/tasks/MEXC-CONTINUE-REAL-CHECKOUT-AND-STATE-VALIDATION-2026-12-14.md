# Continuation — genuine checkout and exact research-state validation

**Parent:** issue #134 remains OPEN; this is a continuation, not a completion claim.  
**Difficulty:** HIGH. **Maximum two substantive cycles or two calendar days.**  
**Start:** next agent activation; record exact UTC start.  
**Mode:** repository-state verification first; pinned MEXC offline evidence only if the checkout and validator gates pass.

## Exact blocker from the preceding attempt

A genuine shallow checkout was attempted from the approved execution environment:

`git clone --depth 1 https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git /tmp/qfr`

It failed with exit status 128:

`fatal: unable to access 'https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git/': Could not resolve host: github.com`

No working tree was created. Connector-fetched file contents are API snapshots, not a Git checkout. The current-main validator source was inspected through the connector but **the exact validator was not run**. Do not claim checkout or validator success.

## Required first gate

1. Obtain a genuine checkout of the current `main` branch in an approved network-enabled environment.
2. Record the exact HEAD SHA, checkout command, UTC time, Python interpreter/version and clean/dirty status.
3. Run exactly `python research/validate_research_state.py` from that checkout.
4. Preserve complete stdout/stderr and exit status.
5. If DNS/transport fails again, record the exact error and stop repository-state integration. Do not use a connector snapshot, reconstructed tree, API-generated pseudo-checkout, proxy/VPN/IP rotation or weakened validator as a substitute.

## If and only if the real checkout and validator pass

Resume the still-open acceptance work in issues #126, #127, #128, #130, #132, #133 and #134 after reconciling their current states and avoiding duplicate work.

- Integrate the independently reconstructed idiosyncratic-volatility portfolio as TEST_COMPLETED_INCONCLUSIVE, not alpha.
- Keep the opening-time history diagnostic on an operational/source-coverage record only.
- Keep the intraday-body, activity-persistence, lower-tail peer-beta and cross-label lead-lag dispositions exactly as published; do not reopen or tune them.
- Reconcile latest overall experiment, latest predictive test, canonical successor issue/task, scorecard, registry, human/machine boards and validator expectations without conflating operational diagnostics with predictive tests.
- Run deterministic tests and the exact validator after any integration.
- Fetch every changed file from post-commit `main` and verify the resulting state.
- Only then screen at most three genuinely distinct mechanisms, quantify readiness/MDE/dependence before outcomes, freeze one, execute one empirical test from the pinned archive and independently reproduce it.
- Create a further successor only after all required acceptance gates pass.

If any acceptance gate fails, keep the affected parent issues open and record the precise discrepancy. Do not force closure to simplify the queue.

## Data boundary if empirical work becomes authorized

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Verify archive and used-member hashes. Do not access protected separate 256-panel indices 584–730.

## Exclusions and safety boundaries

No new MEXC or other market-data requests, workflow edits/dispatches, future capture, trading, paper/mock trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not modify the scheduled wake-up automation. Keep source acceptance and historical-universe acceptance **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

## Completion evidence

A successful handoff requires the genuine checkout SHA, exact validator output/exit status, deterministic-test output, post-commit readback evidence, accurate issue states, updated canonical pointers and one bounded successor. If the checkout gate remains blocked, the only deliverable is an honest blocker report and another bounded continuation; no empirical test or state integration may be claimed.


## Known canonical-pointer drift observed through API inspection (not yet repaired)

The current-main API snapshots are internally inconsistent: the README's latest visible canonical successor still names issue #130; the fetched validator constants expect issue #133 and task `MEXC-NEXT-HYPOTHESIS-AFTER-CROSS-LABEL-LEAD-LAG-REJECTION-2026-12-14.md`; the scorecard snapshot still references issue #130; meanwhile issues #133 and #134 are open continuation tasks and #135 is this new continuation. These are observations from connector-fetched files, not a validator result or a genuine checkout.

After the real-checkout gate passes, determine the single authoritative active task by reconciling all open issues and parent acceptance conditions. Then update README, scorecard, human/machine boards and validator expectations consistently in one controlled integration. Do not blindly set the pointer to #135 if #134 or another parent still owns unfinished acceptance work. Keep all unfinished acceptance issues open.
