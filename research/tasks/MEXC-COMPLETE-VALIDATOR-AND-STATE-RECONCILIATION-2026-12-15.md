# Successor task — multi-route genuine-checkout validation and canonical state reconciliation

**Parent:** issue #133 (partially completed; empirical diagnostic recorded separately; genuine-checkout validator remains blocked).  
**Difficulty:** HIGH. **Maximum four substantive cycles or five calendar days, whichever comes first.**  
**Mode:** pinned MEXC offline evidence only.

## Execution-path correction — mandatory first step

The checkout requirement is about obtaining a genuine Git working copy and executing the exact local validator; it is **not** a requirement to use one specific terminal.

Before declaring the task blocked:
1. Inspect the currently available, already-authorized autonomous execution environments and their actual capabilities.
2. Perform one bounded ordinary DNS/HTTPS Git readiness check in each materially distinct qualifying environment. Do not loop on unchanged failures.
3. If an already-authorized environment has ordinary Git access plus local Python/file execution, obtain a genuine checkout of current `main` there and continue with the exact acceptance steps below.
4. Inspect existing GitHub Actions workflows and prior run evidence only to understand their real capabilities. An Actions workflow is not automatically an interactive agent shell or a general-purpose checkout-and-test service. Do not dispatch or edit workflows under this task.
5. GitHub API/connector reads and writes may support permitted source inspection and repository documentation/issue updates, but they are not a genuine checkout and cannot be used to claim that the exact local validator or deterministic test suite ran.
6. If no already-authorized environment satisfies the full checkout plus local-execution requirement, record `BLOCKED_AUTONOMOUS`, preserve the gate, and state the exact missing capability. Do not ask a person to intervene and do not use ZIPs, manual exports, proxies, host pinning, alternate identities or credential workarounds.

This correction removes the single-terminal assumption only. It does not relax genuine-checkout, exact-validator, deterministic-test, source-provenance or canonical-acceptance requirements.

## First priority: exact validator and #126 acceptance
1. Obtain a genuine Git checkout of current `main` at its exact HEAD using an already-authorized runtime/transport. Do not bypass network controls or use proxy/VPN/IP rotation.
2. Run exact `python research/validate_research_state.py`; record commit SHA, Python version and complete output.
3. Run deterministic tests for the idiosyncratic-volatility raw-to-signal-to-portfolio reconstruction.
4. Reconcile issues #126–#133 against actual current files and acceptance conditions. Close #126 only if every required raw-to-signal-to-portfolio, deterministic, canonical-state and validator condition passes. Do not weaken assertions.
5. Keep #133 open until its own task acceptance conditions are met. Do not call connector-fetched files a checkout.

If checkout remains blocked, record the exact error and retain all affected issues open. A diagnostic reconstruction may be used only if clearly labelled non-checkout.

## Second priority: research-state integration
Review the 2026-12-15 exploratory zero-volume diagnostic report. Do not promote it to the predictive or alpha leaderboard: it was not frozen before outcome inspection and has material typeLabel heterogeneity. If it is registered, classify it as exploratory/inconclusive and preserve its caveats. Reconcile the registry counts, human/machine boards, scorecard, README and validator expectations only when the complete current files are available and tests can be run.

## Third priority: mandatory new empirical test
After validator/state work, screen at most three genuinely distinct mechanisms using only the pinned archive. Exclude every prior frozen mechanism listed in issue #133 and the README, including the zero-volume diagnostic unless a materially distinct mechanism is justified. Estimate independent units, missingness, rank/leverage and attainable uncertainty before outcome inspection; commit a true pre-outcome freeze; run one test against a credible baseline; independently reproduce from the raw archive. No cosmetic parameter variants or broad sweeps.

## Source boundaries
Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories/denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Required handoff
Update all affected records only after independently verified results; fetch/read back changed files from post-commit main; run deterministic tests and validator in the genuine checkout; create one bounded successor task and issue. Report any blocked acceptance gate explicitly.



## Mandatory autonomous-only blocker recovery

Follow the repository-wide [Agent Blocker Recovery Protocol](../../docs/AGENT_BLOCKER_RECOVERY_PROTOCOL.md). Agents MUST avoid every implementation path that depends on a person to run commands, export/upload artifacts, repair DNS, change permissions, dispatch workflows or manually continue the task.

If ordinary DNS/HTTPS Git transport is unavailable in the agent runtime:

1. Set status BLOCKED_AUTONOMOUS after one bounded readiness check.
2. Inspect already-authorized autonomous runtimes and tools. Use an alternate runtime only if it is already available, authorized, and can obtain a genuine Git checkout via ordinary Git transport while preserving all acceptance conditions.
3. GitHub API/connector reads may support explicitly permitted source inspection and issue reconciliation, but they are not a checkout and do not authorize the exact local validator claim.
4. Do not use a GitHub-generated source ZIP, connector-reconstructed directory, user-supplied export, manual artifact upload, proxy/VPN/IP workaround, host pinning, alternate identity, credential workaround, or unapproved workflow/runner dispatch.
5. If no qualifying autonomous route exists, keep #126 and dependent acceptance issues open; do not run empirical work, canonical integration or issue closure ahead of the hard gate. Record exact diagnostics, alternatives assessed, and the precise capability change required for resumption: ordinary DNS resolution plus HTTPS Git access in an approved agent execution environment.
6. On a later agent session, recheck runtime capability and resume from the checkout step automatically when available.

The genuine-checkout, exact-validator, deterministic-test and canonical-acceptance requirements remain unchanged. Do not ask a person to perform an implementation step, and do not claim a validator pass without executing it under the required conditions.
