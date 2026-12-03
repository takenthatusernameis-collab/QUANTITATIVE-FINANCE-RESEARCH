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

## Keep the always-loaded contract lean

Do not append session transcripts, source-screen histories, tool logs, long command allowlists or conditional execution procedures to the always-loaded README. Store each session in a unique timestamped report; keep README limited to the mission, hard boundaries, active operating rules and concise pointers. Move superseded dated summaries to a historical archive without deleting or rewriting their evidence. Load only the specific archived record required for the current decision.

A README or skill becoming longer is not itself progress. Review whether each section must be present at every wake-up. Move conditional detail to a directly linked reference and prove that the bootstrap still points to it. Do not remove a hard boundary merely to reduce tokens.

## Checkpoint format

Use a dated file such as `reports/sessions/YYYY-MM-DD/YYYY-MM-DDTHHMMSSZ_checkpoint-<task>.md`.

Include:
- Checkpoint schema version, unique checkpoint/task IDs and recorded-at UTC timestamp.
- Objective and acceptance criteria.
- Task identity and timebox: start, cycle count, remaining resource budget, implementation deadline and conclusion deadline.
- Repository state: branch, exact observed HEAD SHA, working-tree status if available, relevant PRs/issues and concurrent owner/lease.
- Execution state: workflow/run/job IDs, status, exact source SHA, last completed step and pending/ambiguous side effects.
- Verified facts with primary evidence links and hashes where appropriate.
- Failed attempts: exact error class, changed conditions, counterexamples and what they rule out.
- Decisions and rationale; alternatives rejected.
- Unknowns and unresolved assumptions, explicitly separated from inferences.
- Authorization, scope, data integrity, scientific gates, holdout restrictions, risk tier and stop conditions.
- One safest executable next action, prerequisites and expected postcondition.
- Recovery/rollback: what can be reverted, how to avoid replaying completed actions and what must not be touched.

Keep the checkpoint as short as possible while sufficient for a fresh agent to resume. Put detailed logs and long analysis in separate durable artifacts and link them.

## Handoff and resume protocol

1. Re-read the latest mainline commit and relevant tree/files.
2. Compare current state with checkpoint SHA; inspect intervening commits and concurrent work.
3. Verify referenced runs, artifacts, PRs and source documents still exist and support the claims.
4. Revalidate deadlines, task ownership, authorization and protected boundaries.
5. Continue from current truth, not stale assumptions.
6. Update the checkpoint after material progress; close it with a final disposition.

A checkpoint does not transfer authorization. It cannot extend a timebox, reopen an expired task, authorize a scheduler change or override a newer user instruction.

## Compaction and resume quality check

After writing or updating a checkpoint, verify that it is sufficient for a fresh agent to answer, without the prior transcript:

1. What exact task and bounded scope are active?
2. Which current SHA, run and artifact are authoritative?
3. What is complete, what is failed, and what remains unknown?
4. Which constraints and authorization limits cannot be crossed?
5. Could resuming repeat an external or repository side effect?
6. What single next action is safest, and how will its postcondition be verified?

If any answer is missing, retrieve the primary evidence or record the uncertainty; do not fill gaps by inference. Prefer compact evidence pointers and state transitions over transcript summaries. Validate the checkpoint's referenced paths and SHAs after the commit and again on resume.

## Context emergency

If context is already critically constrained, stop broad exploration and avoid starting new multi-step branches. Write the minimum viable checkpoint first. Preserve exact IDs, SHAs, source references, failures, deadlines and hard constraints. Commit it only if policy and authorization permit; otherwise state that it is uncommitted. Do not compress away uncertainty or negative evidence. Resume only after fresh state reconciliation.
