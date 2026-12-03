# Context, checkpoints and handoffs

Use this note for long-running work, likely context pressure or a handoff to another agent.

## Load only what the task needs

1. Read the README operating contract and reconcile current `main`.
2. Identify the active task, scope, owner, timebox and protected constraints.
3. Read the matching skill only when its trigger applies.
4. Open only the relevant reference, code range, report or workflow log.
5. Keep detailed evidence in files; keep the active conversation focused on decisions and next steps.

Do not bulk-load every report, skill or historical log. Historical notes and checkpoints are navigation aids, not authority over current repository state.

## When to checkpoint

Checkpoint after material state changes and before context becomes unreliable. Warning signs include long tool outputs dominating the conversation, important constraints becoming hard to track, multi-session work, long-running workflows, or the need for another agent to reconstruct decisions.

## What to preserve

Create a unique UTC-timestamped checkpoint or update the session report. Keep it as short as possible while recording:

- Objective, acceptance criteria, task identity and timebox/resource budget.
- Repository branch and exact observed HEAD SHA; active owner or concurrent work.
- Completed work, verified postconditions and links to primary evidence.
- Failed attempts, counterexamples, retry status and unresolved side effects.
- Decisions, rationale, unknowns and explicit distinction between fact and inference.
- Authorization, scope, scientific/data/holdout constraints and stop conditions.
- One safest next action and how its result will be verified.

Never include secrets or sensitive raw payloads. Link to detailed logs and artifacts rather than copying them.

## Resume safely

1. Re-read current `main` and compare it with the checkpoint SHA.
2. Check intervening commits, active runs, current ownership and task expiry.
3. Verify that referenced files, artifacts and run IDs still exist.
4. Confirm whether the prior operation is complete before repeating anything with side effects.
5. Revalidate authorization and protected boundaries.
6. Continue from current evidence, not from stale narrative.

A checkpoint does not grant permission, extend a timebox or make a repeated side effect safe.

## Context emergency

If context is already critically constrained, stop broad exploration. Preserve the exact task, SHA, key evidence, hard constraints, failures and one safe next action first. Do not start another broad branch or claim completion from an incomplete summary.
