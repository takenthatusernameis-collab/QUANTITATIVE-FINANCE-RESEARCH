# Successor task — retry genuine checkout only after GitHub DNS/HTTPS readiness

**Parent:** current validator/checkout continuation; issues #126 and the related canonical-state acceptance issues remain open.  
**Difficulty:** HIGH; maximum two substantive cycles or two calendar days, whichever comes first.  
**Mode:** repository-state gate first; no empirical work before it passes.

## Latest verified blocker

On 2026-12-15 at 12:28 UTC, the approved terminal ran:

```bash
git ls-remote https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git HEAD
```

Git exited 128:

```
fatal: unable to access 'https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git/': Could not resolve host: github.com
```

No genuine checkout was created. The exact `python research/validate_research_state.py` was NOT run. Connector-fetched files are not a checkout.

## First and only initial gate

Perform one bounded ordinary DNS/HTTPS readiness probe in the approved execution environment. Proceed only if `github.com` resolves and ordinary HTTPS Git transport succeeds. Do not repeat unchanged retries if DNS remains unavailable.

If the gate fails, record the exact command, error and exit status; leave all acceptance issues open; do not perform empirical work, canonical state integration or issue closure.

## Required work after the gate passes

1. Obtain a genuine shallow checkout of current `main`; record UTC time, HEAD SHA, exact command, interpreter/version and clean/dirty status.
2. Run exactly `python research/validate_research_state.py` from that checkout; preserve full output and exit status.
3. Reconcile current main, all open parent issues, README, registry, human/machine alpha and predictive/operational boards, scorecard, validator expectations/tests and concurrent work. Resolve pointer drift from source-of-truth evidence, not assumptions.
4. Integrate already completed independent idiosyncratic-volatility portfolio evidence only in its correct class: TEST_COMPLETED_INCONCLUSIVE, not alpha. Preserve operational/source diagnostics as operational evidence, not forecast or alpha.
5. Close #126 or any other parent only if its exact raw-to-signal-to-portfolio, deterministic, canonical-state and validator acceptance conditions all pass. Never weaken validator assertions.
6. Run deterministic tests and the exact validator again after integration. Verify every changed file from post-commit `main`.
7. Only after the repository-state gate and canonical acceptance pass, screen at most three genuinely distinct mechanisms using the pinned offline archive, freeze one before outcome inspection, execute one new falsifiable test and independently reproduce it from raw archive bytes.
8. Update canonical records and prepare one bounded successor task/issue.

## Data boundary if empirical work is later authorized

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

## Prohibitions and status

No new MEXC/other-venue requests, workflow edits/dispatches, future capture, trading/paper trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not modify the scheduled wake-up automation. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Acceptance

A completed handoff must include genuine checkout SHA, exact validator output/exit status, deterministic-test output, post-commit readback evidence, reconciled issue states and synchronized canonical pointers. If DNS/transport is still blocked, the only acceptable result is a precise blocker report; do not manufacture progress.



## Autonomous-only fallback — no human-operated implementation

If the approved agent runtime still cannot resolve github.com, classify this task as **BLOCKED_AUTONOMOUS**. Do not ask the user, an administrator or another person to run a clone, export/upload a checkout, repair DNS, modify permissions, dispatch a workflow or perform any implementation step. Do not create or use a manual-export script.

The next agent must:

1. Perform one bounded ordinary DNS/HTTPS readiness check and record exact command, error and exit status.
2. Inspect already-authorized autonomous execution environments and connectors. Use an alternate runtime only if it is already available, authorized, and can obtain a genuine Git checkout via ordinary Git transport while preserving the original acceptance criteria.
3. Use GitHub API/connector snapshots only for tasks that explicitly allow source inspection without a checkout. Clearly label them as source snapshots; never claim that they satisfy a genuine-checkout or local-validator gate.
4. If no approved autonomous route qualifies, stop without repeating unchanged retries. Keep this task and dependent acceptance issues open with status BLOCKED_AUTONOMOUS. State the exact machine capability needed to resume: ordinary DNS resolution and HTTPS Git access in an approved agent execution environment.
5. Resume the exact checkout, validator and deterministic-test sequence automatically on a later agent session when that runtime capability is present. Do not require a person to provide an artifact.

The repository-wide [Agent Blocker Recovery Protocol](../../docs/AGENT_BLOCKER_RECOVERY_PROTOCOL.md) is mandatory. The existing hard gate remains unchanged: no new empirical hypothesis test, canonical research-state integration, acceptance-issue closure or validator-success claim until a genuine checkout is obtained and the exact validator passes.
