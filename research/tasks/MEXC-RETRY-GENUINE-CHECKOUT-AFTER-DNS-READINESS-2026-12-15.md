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


## Manual-intervention fallback — use instead of repeating an unchanged DNS retry

If the approved agent runtime still cannot resolve github.com, this task is **BLOCKED_AWAITING_HUMAN**, not an invitation to repeat the same probe indefinitely.

### Preferred human action: export a genuine checkout from a network-enabled Windows environment

1. Download the repository script [tools/manual-intervention/export-genuine-checkout.ps1](../../tools/manual-intervention/export-genuine-checkout.ps1) from the current main branch to the local Downloads folder.
2. Open an ordinary PowerShell session on a Windows machine with Git installed and normal authorized HTTPS access. Do not disable organizational execution policy or use a proxy/VPN/IP workaround.
3. Run:
   ```powershell
   & "$HOME\Downloads\export-genuine-checkout.ps1" -OutputPath "$HOME\Desktop\qfr-genuine-checkout-20261215.zip"
   ```
   Choose a new output filename if that file already exists.
4. Upload both the generated ZIP and its adjacent `.manifest.json` file to the active ChatGPT conversation.

The script makes a fresh shallow clone of `main`, verifies branch and clean worktree, preserves the real `.git` metadata in the ZIP, checks that Git objects are present, and writes the archive SHA-256 and exact HEAD SHA to the manifest. The receiving agent must independently verify the manifest hash, extract the archive, and verify `git rev-parse HEAD`, branch `main`, clean worktree, `.git/HEAD` and Git object availability before treating it as a genuine checkout. The agent must then run the exact validator and deterministic tests itself. A GitHub-generated “Download ZIP” without `.git` is not acceptable.

### Alternative human action

If a local Windows environment is unavailable, an authorized administrator may restore ordinary DNS resolution and HTTPS Git access (TCP 443) for the approved agent runtime. Alternatively, the user may run the same exporter in an already-approved Codespace or runner and upload the two artifacts. Do not create or dispatch a workflow, change repository permissions, or introduce a new service unless separately authorized.

### Work allowed while awaiting the artifact

The agent may prepare/verify the intervention package and perform independent, explicitly authorized administrative or documentation work that does not require the checkout. This task's repository-state gate remains controlling: **do not run a new empirical hypothesis test, integrate canonical research state, close acceptance issues, or claim validator success until a genuine checkout is received and the exact validator passes.** Do not create another duplicate DNS-blocker issue; update the existing conditional continuation with fresh evidence.
