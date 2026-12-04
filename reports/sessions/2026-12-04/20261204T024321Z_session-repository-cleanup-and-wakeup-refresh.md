# Repository cleanup and wake-up contract reconciliation

**Recorded (UTC):** 2026-12-04T02:43:21.154Z
**Scope:** Current repository state, active-task reconciliation, unused execution machinery and wake-up prompt.

## Current state

- No source-preflight task or admitted hypothesis implementation remains active.
- The ECB BLS discovery task is closed after its two permitted exact-SHA target runs returned HTTP 400; source acceptance was not established. The candidate remains IDEA — NOT ADMITTED. No model or backtest ran.
- Research dispositions and evidence remain in the hypothesis registry, preregistrations, closure records, generated run artifacts, session reports and historical archive.
- New work must begin from current main and fresh discovery, with a new task scope and timebox where needed.

## Cleanup

- Removed the generic network-egress probe; future source work must test the actual endpoint in a task-specific workflow.
- Retired completed/closed empirical workflow triggers while preserving their implementations, tests, preregistrations and result evidence.
- Removed the deterministic agent decision selector and its test suite; decision/failover guidance is now ordinary README pseudocode.
- Removed a duplicate closed-route control-bridge test.
- Closed the ECB BLS task in its durable task specification and made the active queue empty.
- Preserved historical task specifications that are linked from closure records/session reports and retain unique source-scope or timebox evidence.

## Verified boundaries

- Research admission, exact-SHA execution, source acceptance, preregistration, timeboxes and data/holdout integrity controls remain.
- The PR #15 control surface remains open/draft and unmerged.
- No scheduled ChatGPT/app automation, external system, secret, permission or credential was changed.
- No live order or capital deployment was enabled.
