# Agent blocker recovery and autonomous-alternatives protocol

**Status:** Mandatory operating policy  
**Applies to:** Every research-factory agent, wake-up and handoff  
**Authority:** This protocol supplements the README operating contract. It does not waive task-specific acceptance gates, safety boundaries, permissions or user authorization.

## 1. Operating rule

The factory MUST seek autonomous ways to complete work. Agents MUST avoid implementation methods, execution paths and handoffs that require a person to perform routine implementation steps, run commands, upload artifacts, approve ordinary workflow steps, repair the runtime, or manually continue the task.

A blocked implementation is not permission to improvise an invalid substitute. The agent must search for an already-authorized automated alternative that preserves the requested semantics, evidence and acceptance conditions. If no such alternative exists, report BLOCKED_AUTONOMOUS, preserve the gate and leave a machine-actionable continuation. Do not turn the user into the missing runtime.

Do not loop on the same failed command, wait indefinitely, weaken acceptance criteria or manufacture a pass.

## 2. Required autonomous recovery sequence

For every material blocker:

1. **Classify the dependency.** Identify the exact blocked deliverable, prerequisite, task/issue, failure class and acceptance conditions.
2. **Perform one bounded diagnosis.** Use the smallest ordinary, authorized check that can distinguish the cause. Repeat only when there is new evidence, a changed runtime or a specific materially different approved route.
3. **Search authorized autonomous alternatives.** Inspect available connectors, tools, execution runtimes, existing repository capabilities, cached/previously captured artifacts and permitted implementation designs. Prefer the least complex route that preserves full evidence and semantics.
4. **Compare against the acceptance contract.** For each plausible route, state what it proves, what it cannot prove, freshness/provenance, limitations, authorization and whether it truly satisfies the original gate. A source snapshot, cached result, partial reconstruction or weaker test is not equivalent unless the task explicitly accepts it.
5. **Execute the best compliant route.** Continue without asking a person to run commands, upload data, repair infrastructure, approve a routine step or manually operate the implementation. Do not request credentials or attempt to bypass access controls.
6. **Keep independent work moving only where authorized.** Complete work that does not depend on the missing prerequisite when the active task permits it. A task-specific stop-until-gate instruction takes precedence; do not perform empirical tests, canonical integration or issue closure ahead of such a gate.
7. **Stop cleanly if no autonomous route qualifies.** Record BLOCKED_AUTONOMOUS, exact diagnostics, alternatives assessed and the precise capability change required for resumption. Do not create a human-operated fallback.
8. **Resume from verified machine evidence.** On a later agent session, first recheck whether the approved runtime/tool capability has changed. Continue from the exact blocked step; do not redo verified completed work.

## 3. Prohibited human-dependent implementation paths

Agents MUST NOT:

- ask the user, repository owner, administrator or another person to run commands, export files, upload artifacts, click through setup, repair DNS, change permissions, dispatch workflows or perform implementation steps as the proposed solution;
- create scripts, runbooks or task instructions whose purpose is to make a human perform a blocked implementation step;
- make routine progress conditional on a manual approval when an already-authorized autonomous route exists;
- rely on a user-supplied export to satisfy a task's machine-execution or genuine-checkout acceptance gate;
- describe a manually operated route as an autonomous alternative.

Security and authorization rules still apply. If an operation requires approval or permission that has not been granted, do not bypass it or ask someone to perform a prohibited workaround. Record the missing authorization as an autonomous blocker and preserve the gate.

## 4. GitHub checkout / DNS example

When a task requires a **genuine Git checkout** and the agent runtime cannot resolve github.com:

- Perform one bounded ordinary DNS/HTTPS Git readiness check and record exact commands, outputs and exit statuses.
- Use only already-authorized autonomous execution environments and ordinary Git transport. If an approved runtime with working DNS/Git transport is already available, obtain the genuine checkout there.
- Existing GitHub API/connector tools may be used for source inspection, issue reconciliation or other work explicitly permitted without a checkout. Clearly label those results as API/source snapshots.
- A GitHub-generated source ZIP, connector-fetched file tree, reconstructed directory or user-uploaded export is not a genuine checkout and cannot satisfy an exact checkout/local-validator requirement.
- Do not use proxy/VPN/IP rotation, host pinning, alternate identities, credential workarounds, manual exports, manual uploads or an unapproved workflow/runner dispatch.
- If no approved autonomous runtime can obtain the checkout, set BLOCKED_AUTONOMOUS, retain the validator and dependent integration gates, and specify the machine capability needed to resume: ordinary DNS resolution plus HTTPS Git access in an approved agent execution environment.

This preserves the original checkout and validator standard. It does not require the user to become the execution environment.

## 5. Boundaries and precedence

- Task-specific acceptance conditions remain controlling. This protocol finds an autonomous way to satisfy them; it does not remove or weaken them.
- Never bypass access controls, network controls, security policy, permission checks or review gates.
- Do not request, expose or relay passwords, API keys, session cookies or other secrets.
- Do not change schedules, cron, automation, workflows, market-data acquisition, trading or capital deployment unless a separate task and explicit authorization permit it.
- Do not claim a validator pass from source inspection, an API snapshot, a conditional reproduction or a test not actually executed under the required conditions.
- Keep source acceptance, historical-universe acceptance and strategy-alpha status unchanged unless independently accepted evidence justifies a change.

## 6. Status vocabulary

Use these statuses explicitly:

- BLOCKED_AUTONOMOUS — no available authorized autonomous path currently satisfies the required implementation/acceptance gate.
- PARTIALLY_UNBLOCKED — independent authorized work has progressed, while a named dependency remains blocked.
- RESUMED_AFTER_CAPABILITY_CHANGE — an approved execution/tool capability changed and the exact missing operation was independently completed.
- COMPLETED — every original acceptance condition passed.

Do not use BLOCKED_AWAITING_HUMAN. Do not prepare a successor that merely repeats the same failed command without new evidence or a changed capability.

## 7. Required session closeout

Before ending a blocked session, report: the exact blocker; commands and diagnostics; approved autonomous alternatives evaluated; why none met the acceptance contract (if blocked); work completed independently; the precise runtime/tool capability required to resume; and the acceptance gates that remain open.

A blocked successor must be machine-actionable and resumable by a later agent without depending on a person to perform the implementation.
