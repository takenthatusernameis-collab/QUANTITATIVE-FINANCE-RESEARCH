# Successor task — complete genuine-checkout validation and canonical state reconciliation

**Parent:** issue #133 (partially completed; empirical diagnostic recorded separately; genuine-checkout validator remains blocked).  
**Difficulty:** HIGH. **Maximum four substantive cycles or five calendar days, whichever comes first.**  
**Mode:** pinned MEXC offline evidence only.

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


## Mandatory blocker recovery and manual-intervention route

Follow the repository-wide [Agent Blocker Recovery Protocol](../../docs/AGENT_BLOCKER_RECOVERY_PROTOCOL.md). Do not loop on an unchanged DNS failure or leave the successor with only another retry instruction.

If ordinary DNS/HTTPS Git transport is unavailable in the agent runtime:

1. Classify the checkout as BLOCKED_AWAITING_HUMAN after one bounded readiness check.
2. Ask the user to run [the genuine-checkout PowerShell exporter](../../tools/manual-intervention/export-genuine-checkout.ps1) in a normal network-enabled Windows environment and upload both the generated ZIP and adjacent SHA-256 manifest. The exact command and alternative approved-admin/Codespace route are in [the conditional continuation task](MEXC-RETRY-GENUINE-CHECKOUT-AFTER-DNS-READINESS-2026-12-15.md).
3. Verify the archive hash and manifest; extract it; independently verify the .git directory, Git objects, current main branch, HEAD commit and clean worktree. Only then call it a genuine checkout.
4. Resume the exact validator and deterministic tests. Do not treat GitHub-generated source ZIPs, connector/API file snapshots or a pasted validator result as a genuine checkout.

Until this gate passes, this task still prohibits a new empirical test, canonical research-state integration, acceptance-issue closure or a validator-success claim. Independent work may continue only when separately authorized and not prohibited by an active task gate. Do not change schedules, workflows, market-data acquisition, trading/capital or protected-data boundaries to work around the blocker.
