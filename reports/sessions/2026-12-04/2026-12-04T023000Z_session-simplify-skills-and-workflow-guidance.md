# Simplify skills and use session guidance instead of unnecessary workflows

**Date:** 2026-12-04  
**Scope:** Repository skill design, agent-session guidance and documentation-only CI enforcement.

## Changes

- Added `skills/simplicity/SKILL.md` with session pseudocode for choosing the smallest effective solution and avoiding duplicate skills, unnecessary files, scripts, tests and workflows.
- Replaced skill maturity categories and promotion steps with direct rules: search first, extend an existing skill when purposes overlap, create only for a distinct reusable task or explicit request, and revise/merge/delete guidance based on actual usefulness.
- Simplified `skills/continuous-improvement/SKILL.md` and removed the separate skill-promotion evaluation reference.
- Removed status labels from all active skill documents.
- Simplified the research-factory performance skill without changing its evidence and scientific-integrity requirements.
- Removed `research/test_skill_policy.py` and `research/test_skill_catalog.py`; these enforced prose/documentation conventions rather than executable research behavior.
- Removed README/skills-only triggers from `.github/workflows/research-admission-guard.yml`. It now runs for research-file and workflow changes.
- Removed the first-line README prose check from `research/admission_guard.py` and its matching test. The wake-up instruction itself remains as the first README line.
- Kept automated checks for preregistration/timeboxes, unique hypothesis IDs, research workflow admission gates and actual code regression tests. Existing empirical research workflows were not changed.

## Verification

- Final active skill set: simplicity, continuous improvement and research factory performance evaluation, plus the conditional operations/context references.
- Confirmed no skill status terminology remains in active skill documents.
- Confirmed the old documentation-only tests and skill-evaluation framework were removed and no stale active links remain.
- Admission-guard run [#508](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47251833167) passed against the research/code/workflow changes: `RESEARCH_ADMISSION_GUARD=PASS`; **523 tests passed**.
- Subsequent mainline changes were documentation wording only; README and skill changes no longer trigger the admission workflow.

## Boundaries preserved

No scheduled ChatGPT/app automation or external system was changed. Research preregistration, timeboxes, source acceptance, data provenance, holdout protection, data integrity and reproducibility remain in place. No live trading or capital deployment was enabled.
