# Agent blocker recovery and manual-intervention protocol

**Status:** Mandatory operating policy  
**Applies to:** Every research-factory agent, wake-up and handoff  
**Authority:** This protocol supplements the README operating contract. It does not waive a task-specific acceptance gate, safety boundary, approval requirement or user authorization.

## 1. Operating rule

A blocked implementation is a blocked workstream, not automatically a reason to stall the entire factory. Agents MUST actively look for a compliant alternative, including a bounded action that requires the user, repository owner, network administrator or another authorized human to intervene.

Do not loop on the same failed command, repeatedly restate the blocker, silently weaken acceptance criteria, or wait indefinitely. Separate the blocked dependency from work that can still progress.

## 2. Required recovery sequence

For each material blocker:

1. **Classify it.** Record the exact blocked deliverable, prerequisite, affected task/issue, whether the blocker is environmental, access/authorization, missing input, missing capability, or an implementation defect.
2. **Make one bounded diagnosis.** Run the smallest ordinary, authorized check that can distinguish the cause. A further attempt is justified only by new evidence, a changed environment, or a specific alternative—not by elapsed time alone.
3. **Search for equivalent compliant alternatives.** Consider, in order:
   - an already-authorized tool, runtime, connector or execution environment;
   - a different implementation that preserves the same semantics, evidence, reproducibility and acceptance conditions;
   - a human-operated action in an approved environment;
   - an administrator/operator intervention to restore the missing prerequisite.
4. **Compare alternatives against the acceptance contract.** State what each route proves, what it does not prove, its risks, required permissions, and whether it preserves the original deliverable. A convenient approximation is not an equivalent substitute.
5. **Create a manual-intervention package when needed.** Do not merely say “needs manual intervention.” Specify the exact actor, action, commands or UI steps, inputs, expected output/artifact, verification method, and how to return the result to the agent.
6. **Keep the factory moving safely.** Continue independent work that is explicitly authorized and does not depend on the blocked prerequisite. Do not cross a task's explicit “stop until gate passes” condition, mutate canonical state prematurely, or close an issue to manufacture progress. If no independent work is permitted, leave a precise, actionable manual handoff rather than retrying.
7. **Resume from evidence.** Verify the human-provided artifact/output before trusting it. Record the evidence and continue from the exact blocked step; do not restart completed work unnecessarily.

## 3. Manual-intervention package — required fields

Every human-dependent blocker handoff must contain:

- **Blocked outcome:** what cannot currently be completed.
- **Why automation cannot complete it:** exact observed error and failed prerequisite.
- **Who must act:** user, repository owner, network administrator, platform operator or other authorized role.
- **Minimum required permission:** least privilege; never request passwords, API keys, session cookies or other secrets in chat.
- **Exact action:** copy/paste command or unambiguous UI steps, with platform-specific instructions where helpful.
- **Inputs and outputs:** exact files, metadata, logs or confirmation to return.
- **Acceptance check:** how the agent will verify authenticity, freshness, completeness and integrity.
- **Fallback:** the next safe alternative if the manual action also fails.
- **Unblocked work:** what can continue in parallel and what remains gated.

Ask for one concrete intervention at a time. Make the smallest action sufficient to unblock the work. Do not ask the user to perform broad troubleshooting or expose credentials.

## 4. GitHub checkout / DNS example

When an exact task requires a **genuine Git checkout** and the agent runtime cannot resolve github.com:

- Perform one ordinary DNS/HTTPS readiness check and record the exact command, error and exit status.
- Do not use proxy/VPN/IP rotation, host pinning, alternate identities, credential workarounds, a GitHub-generated source ZIP, or a connector-reconstructed directory.
- Offer the operator-assisted route in [the genuine-checkout handoff](../research/tasks/MEXC-RETRY-GENUINE-CHECKOUT-AFTER-DNS-READINESS-2026-12-15.md): run [the PowerShell exporter](../tools/manual-intervention/export-genuine-checkout.ps1) in a normal network-enabled Windows environment, then upload the resulting ZIP **and** manifest to the active conversation.
- The ZIP must preserve the real .git metadata. The receiving agent must extract it and verify git rev-parse HEAD, the main branch, a clean worktree, .git/HEAD and Git object availability before calling it a genuine checkout. Verify the archive SHA-256 against the manifest.
- If local execution is not possible, ask an authorized administrator to restore ordinary DNS and HTTPS Git access (TCP 443) for the approved runtime, or ask the user to run the same export in an approved Codespace/runner and return the artifact. Do not change repository workflows or dispatch new runners unless separately authorized.
- A GitHub API file snapshot may support source inspection or a task-permitted documentation change, but it does not satisfy a genuine-checkout or local-validator requirement.

This route moves the missing network capability to an approved human-controlled environment; it does not lower the validator's acceptance standard.

## 5. Boundaries and precedence

- A manual route must comply with repository, platform, organization and user authorization.
- Never bypass access controls, network controls, security policy, or review/approval gates.
- Do not expose or request credentials in chat. Prefer public read-only access and short-lived, least-privilege mechanisms managed by the user.
- Do not change schedules, cron, automation, workflows, market-data acquisition, trading or capital deployment unless a separate task and explicit authorization permit it.
- Do not convert an incomplete test, source gap, API snapshot or conditional reproduction into a pass.
- Task-specific acceptance conditions remain controlling. This protocol finds a way to satisfy them; it does not unilaterally remove them.
- Keep source acceptance, historical-universe acceptance and strategy-alpha status unchanged unless independently accepted evidence justifies a change.

## 6. Status and handoff vocabulary

Use one of these explicit statuses:

- BLOCKED_AUTONOMOUS — the agent cannot complete the step with current approved capabilities.
- BLOCKED_AWAITING_HUMAN — an exact manual-intervention package has been issued.
- PARTIALLY_UNBLOCKED — independent authorized work has progressed, while a named gate remains blocked.
- RESUMED_AFTER_EVIDENCE — the missing prerequisite was supplied and independently verified.
- COMPLETED — all original acceptance conditions passed.

Every successor task must name the blocked gate, the exact manual action that unblocks it, the artifact/evidence expected, and the work that may proceed meanwhile. Never prepare a successor that merely repeats the same failed command without a changed prerequisite.

## 7. Required session closeout

Before ending a blocked session, the agent must report: the exact blocker; alternatives evaluated; the selected manual route (or why none is valid); the concrete human action requested; the evidence required; remaining acceptance gates; and any independent work completed. If the task explicitly prohibits parallel work, say so and preserve that gate.
