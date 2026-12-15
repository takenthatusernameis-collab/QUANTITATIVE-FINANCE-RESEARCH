# Successor task — resume exact validator only after genuine Git transport is available

**Parent:** issues #126, #134 and #135 remain open.  
**Difficulty:** HIGH; maximum two substantive cycles or two calendar days after activation.  
**Mode:** repository-state verification first. No empirical work until the genuine-checkout and validator gate passes.

## Why this task is conditional

The preceding agent attempted:

```bash
git ls-remote https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git HEAD
```

It failed with exit status 128:

```
fatal: unable to access 'https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git/': Could not resolve host: github.com
```

No checkout was created and `python research/validate_research_state.py` was not run. Repeating the same command in an unchanged environment is not substantive progress.

## Activation prerequisite

Before any repository mutation, perform one bounded ordinary DNS/HTTPS readiness probe in the approved execution environment. Proceed only if `github.com` resolves and ordinary HTTPS Git transport succeeds. Do not use a proxy, VPN, IP pinning, alternate identity, API-generated pseudo-checkout, reconstructed tree or any access-control workaround.

If the prerequisite fails, record the exact error and stop. Do not edit canonical state, run an empirical test, close issues or claim validator success.

## Required work once the prerequisite passes

1. Obtain a genuine shallow Git checkout of current `main`.
2. Record UTC time, exact checkout command, HEAD SHA, Python interpreter/version and clean/dirty status.
3. Run exactly `python research/validate_research_state.py` from that checkout.
4. Preserve complete stdout/stderr and exit status.
5. Reconcile the current states and parent conditions of issues #126–#135; do not rely on stale README or issue pointers without checking current main and every open issue.
6. Only if the validator passes, integrate the already-completed independent idiosyncratic-volatility portfolio reproduction as TEST_COMPLETED_INCONCLUSIVE (not alpha), and retain operational/source diagnostics in their correct claim classes.
7. Synchronize registry, predictive/operational boards, alpha board, scorecard, README, validator expectations and canonical successor pointers in a controlled change.
8. Run deterministic tests and the exact validator after integration; read back all changed files from post-commit main.
9. Close parent issues only when their explicit acceptance conditions pass. Otherwise leave them open with exact blockers.
10. Only after all required acceptance gates pass may the agent screen, freeze, execute and independently reproduce one genuinely new test using the pinned offline archive, then prepare the next bounded task.

## Data boundary if empirical work becomes authorized

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Verify archive and used-member hashes. Do not access protected separate 256-panel indices 584–730.

## Exclusions

No new MEXC or other market-data requests, workflow edits/dispatches, future capture, trading, paper/mock trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not modify the scheduled wake-up automation. Keep source acceptance and historical-universe acceptance NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Completion evidence

A successful handoff requires a genuine checkout SHA, exact validator output/exit status, deterministic-test output, post-commit readback evidence, accurate issue states and synchronized canonical pointers. If network readiness remains unavailable, the only deliverable is an exact blocker record; do not manufacture progress by repeating unchanged attempts.
