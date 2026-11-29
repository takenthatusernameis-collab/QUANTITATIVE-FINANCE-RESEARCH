# Session report — closed-workflow rerun prevention

- Session ID: `session-closed-workflow-recovery`
- Timestamp: `2026-11-29T08:12:23Z`
- Starting main: `add6db44756ef43caa579c11a75a6505530d31f3`
- Objective: investigate an unintended repeat execution caused by an unrelated registry update, retire the closed workflow and enforce a repository-wide regression guard.

## Incident and impact

The TGA triage commit updated the global hypothesis registry and used the repository's required `[QFR-ADMIT] research:` prefix. That correctly triggered the admission guard, but it also triggered the old `.github/workflows/term-spread-industry-dispersion.yml` because its `push.paths` included `research/HYPOTHESIS-REGISTRY.md`. Its only job-level condition checked the commit prefix; it did not check whether the hypothesis remained active.

The resulting unintended run was [46241014588](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46241014588):

- Event: `push`, source commit `3f73a5546f5de0381974b2c057ea51d1730f79eb`.
- It re-executed the already **CLOSED — REJECTED** frozen term-spread/industry-dispersion specification.
- Train/validation/test counts remained 4,511 / 1,574 / 1,575. The validation RMSE improvement was -0.0088%, test improvement was +0.0516%, standardized coefficient was -0.0056667, and the 95% block-bootstrap interval crossed zero ([-0.000182, +0.000582]). The disposition remained REJECTED.
- The test sample dates were unchanged from the original run; the latest industry observation remained 2026-09-30 and the test sample ended 2026-09-23. This is not a new hypothesis, independent replication or daily-KPI result.
- The workflow persisted the run manifest at `reports/generated/term-spread-industry-dispersion/46241014588/result.json` in commit [78e2d4c](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/78e2d4c9bc5e575abdfa67f0bf62849bb2f89e4e). The artifact and commit are retained for audit; no evidence was deleted.

## Repair implemented

1. **Retired the closed workflow.** Deleted `.github/workflows/term-spread-industry-dispersion.yml` in [commit add6db4](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/add6db44756ef43caa579c11a75a6505530d31f3). The hypothesis module, preregistration, original result, registry disposition and unintended duplicate manifest remain intact.
2. **Added a structural admission guard.** `research/admission_guard.py` now rejects any push-triggered empirical workflow whose path filter includes the global `research/HYPOTHESIS-REGISTRY.md`. A registry update must not start unrelated research.
3. **Added a regression test.** `research/test_admission_guard.py` verifies that even a workflow with the correct admission-prefix check fails admission if the global registry is a push trigger.
4. **Updated the README operating contract.** It now prohibits registry-triggered experiments, requires push paths to be scoped to the exact hypothesis, and requires closed execution paths/bridge commands to be retired unless a separate replication is preregistered.
5. **Updated the hypothesis registry.** The unintended run is recorded as a duplicate execution, not a new result or KPI item. The original REJECTED disposition remains unchanged.

## Verification

- Scanned all workflow files. The term-spread workflow was the only push-triggered workflow whose paths included the global hypothesis registry; it has been deleted. The Treasury auction source-preflight push workflow is scoped to its own preregistration, implementation and tests.
- The repository admission-guard workflow [46241466719](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46241466719) completed successfully.
- Its log reports **92 tests passed**, including the new registry-trigger regression test.
- The README, registry, guard and test changes are on main at commit [763fb97](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/763fb97a87ee90f6b3510b89b5c3164ad190003b).

## Daily KPI and research decision

The 2026-11-29 minimum was already met by the distinct BGCR real-data forecast [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), closed REJECTED under its frozen criteria. The accidental term-spread repeat does not count. No additional backtest was run, no closed hypothesis was reopened, and no strategy was promoted.

The Treasury TGA candidate remains **IDEA — NOT ADMITTED** with the source gates recorded in the preceding [full-history triage report](2026-11-29T080427Z_session-tga-full-history-audit-triage.md). The TGA parser fixes are regression-tested, but the 5,312-document audit has not been rerun on the repaired parser; five historical timing-note gaps and two API/PDF reconciliation discrepancies remain unresolved.

## VERIFIED

- Exact trigger path and commit-prefix cause of the duplicate run.
- Duplicate run's source SHA, data coverage, unchanged sample dates, metrics, REJECTED disposition and persisted evidence.
- Closed term-spread workflow deletion; historical code and evidence retained.
- Global-registry push-path guard and regression test.
- Successful 92-test admission-guard run.
- No other workflow used the global registry as a push trigger at the time of the scan.

## UNVERIFIED / BLOCKED

- No independent replication of the term-spread hypothesis was preregistered or performed; the accidental repeat must not be interpreted as one.
- The TGA full-history source acceptance gates remain unresolved as documented in the preceding report.

## NEXT

1. Keep global registry updates bookkeeping-only; never use them as empirical workflow triggers.
2. Keep the term-spread hypothesis closed. Any genuinely new study must have a new hypothesis ID, a fresh timebox and independent confirmation data.
3. Continue the TGA source triage only through the bounded revalidation and reconciliation work recorded in the latest TGA report; do not start a model/backtest while source acceptance is NOT_ACCEPTED.
4. Continue independent research rather than allowing a closed or blocked workstream to stall the factory.
