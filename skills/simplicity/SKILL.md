---
name: simplicity
description: Keep the research repository and agent workflows as simple as possible. Use before adding skills, files, code, tests, scripts, workflows, templates or process controls.
---

# Simplicity

Solve the actual problem with the smallest change that is clear, safe and maintainable.

## Session pseudocode

```text
inspect the current system and relevant skills
if the task is already solved:
    stop
if this is a one-off:
    do it directly; record a lesson only if it will help later
if useful guidance already exists:
    improve that guidance instead of creating another skill
if the task is genuinely distinct and reusable:
    add one short skill with a clear purpose
if the work is agent judgement, planning, routing or handoff:
    use plain text steps or pseudocode in the session/skill
if the work needs repeatable computation or a machine-verifiable check:
    use code, tests or a workflow only when that is materially useful
remove duplicate, stale or unused material
verify the actual outcome and important boundaries
```

## Rules

- Search existing skills, README guidance, code and workflows before adding anything.
- Prefer one source of truth. Extend an existing file when the purpose overlaps; create a new file only for a distinct need.
- Keep skills short: purpose, trigger, useful steps, expected result and essential boundaries. Start using a clear skill directly and explain untested assumptions in plain language.
- Do not create a GitHub Actions workflow, script, schema, dashboard or automated test merely to make an agent follow written instructions.
- Prefer session-level checklists and pseudocode for decisions that require context or judgement.
- Keep automation for real recurring execution, expensive/repeatable computation, or objective code/data-integrity checks where it reduces meaningful risk or effort.
- Before adding a layer, ask whether it removes a real repeated problem. If not, leave it out.
- Merge or delete guidance that is duplicated, obsolete, unused or more expensive to maintain than its value.

Written guidance does not grant authorization or replace scientific, security, privacy or data-integrity safeguards. Never change scheduled automations or external systems without explicit authorization.
