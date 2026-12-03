# Context management and durable handoffs

Use this reference for long-running, multi-session or context-intensive tasks.

## Operating principle

Progressive disclosure is a reliability control, not merely a token-saving trick. Keep active context focused on the current decision while preserving complete evidence outside the context window.

## Loading order

1. Read the current wake-up contract and latest repository state.
2. Identify the active task, constraints, deadline and current owner.
3. Read relevant skill metadata and only the matching skill body.
4. Retrieve the exact linked reference, source range, log segment or code needed for the next step.
5. Expand retrieval only when evidence is incomplete or a decision depends on more detail.

Do not bulk-load the repository, all historical reports or all skill files by default. Search first, then read the smallest relevant range. Follow file pagination/range continuation correctly.

## When to checkpoint

Checkpoint at material state transitions and before likely context loss. Warning signs include: active context dominated by long tool output; important constraints becoming difficult to keep simultaneously in view; a task spanning multiple sessions; a tool call or workflow outliving the current context; or a fresh agent needing to reconstruct decisions from a long transcript.

Do not use a fixed percentage as a substitute for judgment. If remaining-context indicators are available, use them; otherwise use these warning signs and checkpoint early.

## Checkpoint format

Use a dated file such as `reports/sessions/YYYY-MM-DD/YYYY-MM-DDTHHMMSSZ_checkpoint-<task>.md`.

Include:
- Objective and acceptance criteria.
- Task identity and timebox: start, cycle count, implementation deadline, conclusion deadline.
- Repository state: branch, exact HEAD SHA, working-tree status if available, relevant PRs/issues.
- Execution state: workflow/run/job IDs, status, exact source SHA and artifact links.
- Verified facts with primary evidence links.
- Failed attempts: exact error class, changed conditions, counterexamples and what they rule out.
- Decisions and rationale; alternatives rejected.
- Unknowns and unresolved assumptions.
- Authorization, scope, data integrity, scientific gates, holdout restrictions and stop conditions.
- One safest executable next action, prerequisites and expected postcondition.
- Recovery/rollback: what can be reverted and what must not be touched.

Keep the checkpoint as short as possible while sufficient for a fresh agent to resume. Put detailed logs and long analysis in separate durable artifacts and link them.

## Handoff and resume protocol

1. Re-read the latest mainline commit and relevant tree/files.
2. Compare current state with checkpoint SHA; inspect intervening commits and concurrent work.
3. Verify referenced runs, artifacts, PRs and source documents still exist and support the claims.
4. Revalidate deadlines, task ownership, authorization and protected boundaries.
5. Continue from current truth, not stale assumptions.
6. Update the checkpoint after material progress; close it with a final disposition.

A checkpoint does not transfer authorization. It cannot extend a timebox, reopen an expired task, authorize a scheduler change or override a newer user instruction.

## Context emergency

If context is already critically constrained, stop broad exploration and avoid starting new multi-step branches. Write the minimum viable checkpoint first. Preserve exact IDs, SHAs, source references, failures, deadlines and hard constraints. Commit it only if policy and authorization permit; otherwise state that it is uncommitted. Do not compress away uncertainty or negative evidence. Resume only after fresh state reconciliation.
