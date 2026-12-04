# Expedite skill development and add factory performance evaluation

**Date:** 2026-12-04  
**Scope:** Repository-only skill development policy and research-factory performance evaluation.  
**Disposition:** Implemented; final admission-guard verification passed.

## Objective

Reduce unnecessary delay in creating useful repository skills and add a focused skill for evaluating research-factory performance. Preserve scientific, security, authorization and external-automation boundaries.

## Changes committed

- Added `skills/research-factory-performance-evaluation/SKILL.md` as a 63-line `PROVISIONAL` skill. It reviews empirical research output, evidence quality, research-versus-operations effort, operating reliability, diversity/duplication, bottlenecks and proportionate skill impact.
- Updated the README skill lifecycle: one well-documented reusable failure or recurring bottleneck can justify a scoped provisional candidate; an explicit user request can trigger immediate creation. Low-risk provisional guidance may be applied immediately once its trigger, prerequisites, postconditions and boundaries are documented. Two independent successful executions and a paired baseline are no longer general prerequisites.
- Updated `skills/continuous-improvement/SKILL.md` with fast-path creation, one representative replay for ordinary initial verification, optional baseline comparisons, and stronger checks for high-impact procedures.
- Updated `research/test_skill_policy.py` to cover the new lifecycle and new performance-evaluation skill.

## Verification and corrections

- Admission-guard run [#496](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47251009381) failed on two case-sensitive test wording assertions. The policy implementation itself passed the structural admission guard.
- Admission-guard run [#497](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47251094456) failed on one remaining wording mismatch in the new test.
- Corrected the assertions and verified final commit [`9e069d5`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9e069d585aec17f0ac1c275822a997f7fa03ba80) with admission-guard run [#498](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47251189263): `RESEARCH_ADMISSION_GUARD=PASS`; **536 tests passed, 10 skipped**.

## Boundaries preserved

- No app-level or scheduled automation was changed.
- No external system was changed.
- Research admission, preregistration, timeboxes, source acceptance, holdout protection, data integrity and reproducibility remain hard requirements.
- No live trading or capital deployment was enabled.

## Evidence status and next action

The new performance-evaluation skill is intentionally `PROVISIONAL`. Its document/policy checks pass, but its impact on actual research throughput has not yet been measured. Apply it on the next appropriate factory review; compare against an available prior period and report causal skill uplift only if a fair baseline exists.
