# Candidate-pipeline intervention — 2026-12-05

## Objective

Repair the recurring research-factory failure in which a source-preflight task closes and its useful reserve ideas are not retained as actionable follow-on work. Keep scientific admission, provenance, timeboxes and external-action authorization unchanged.

## Baseline and diagnosis

Baseline main SHA: `521d6315d6dae9d3c2e02466d8f20c9bb92ca171`.

The active queue had no current assignment. The December 2 discovery task had compared three materially different ideas, but its source-screen closure did not leave a durable, operational reserve pipeline. The wake-up contract said to continue independent research when blocked, while the actual queue rule sent the next wake-up back to fresh discovery. This created a reset between candidate tasks.

The existing registry also mixes hypothesis outcomes with candidate-stage ideas. The intervention separates those states rather than expanding the admission guard or adding orchestration.

## Changes committed to main

- Added [research/CANDIDATE-PIPELINE.md](../../../research/CANDIDATE-PIPELINE.md) as the durable inventory for unadmitted candidates, with explicit states, evidence, blockers, re-entry conditions and next actions.
- Added [the SPF dispersion source-preflight task](../../../tasks/SPF-DISPERSION-TREASURY-CURVE-VOL-SOURCE-PREFLIGHT.md) as the next bounded candidate screen. It is not an admitted hypothesis and authorizes no model or backtest.
- Updated [tasks/ACTIVE-QUEUE.md](../../../tasks/ACTIVE-QUEUE.md) so it points to one active assignment while the candidate pipeline remains durable and separate.
- Updated [README.md](../../../README.md) so an empty/closed assignment advances the next eligible pipeline candidate; new discovery is used to replenish the pool, not to discard it.
- Added candidate-level fallback rules: one candidate's failed timebox closes or parks that candidate only; the next eligible candidate advances; the parent pipeline is not reset.
- Kept admission gates unchanged. Candidate inventory does not imply source acceptance or admission. Aim for one screen-next candidate and two genuine reserves where evidence supports them; do not pad the pool.

## First candidate screen — evidence and result

The first candidate is cross-sectional professional-forecaster disagreement as a possible predictor of subsequent Treasury curve realized variance.

Official Philadelphia Fed references:

- [Cross-sectional forecast dispersion](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/dispersion-forecasts) describes D1/D2/D3 measures and workbooks for quarterly surveys since 1968Q4. The current files were last updated 2026-11-16.
- [SPF documentation](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) was last updated 2026-11-20. It documents the data structure and confirms the first real-time Philadelphia Fed survey was 1990Q3; the 1990Q2 survey was not conducted in real time.
- [Historical release dates](https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/spf-release-dates.txt) lists dates from 1990Q2 and states that true dates before 1990Q2 are unknown. It records shutdown-related delays and the 2025Q4 missing historical jump-off values for most variables, with interest-rate exceptions.
- The [SPF main page](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) links an errata record last updated 2025-05-16.

The actual official Excel workbooks could not be retrieved in this runtime. The web reader returned internal errors for the XLSX URLs; the container download failed; direct curl failed with DNS resolution before any HTTP response. No workbook bytes, hash, sheet layout, row count, missingness, original-vintage reconciliation, target-history audit or data-use terms were obtained.

Disposition:
- Feature source: **NOT ACCEPTED** (binary retrieval and workbook inspection incomplete).
- Target source: **NOT TESTED / NOT ACCEPTED**.
- Candidate: **unadmitted**.
- One substantive source-feasibility cycle used; one remains only if a materially different, already-authorized retrieval path is available.
- This is an execution-environment failure before HTTP, not an HTTP rejection by the Philadelphia Fed and not a performance result.
- The current main-branch PR-dispatch listener has no SPF-specific allowlisted command. No new runner or command was self-authorized. Do not alter PR #15.

The active task has a LOW two-cycle cap and deadline 2026-12-07T19:24:04Z. If no approved acquisition route exists for Cycle 2, close the candidate INCONCLUSIVE/INFEASIBLE, preserve its re-entry condition and advance/replenish the pipeline. Do not leave it indefinitely active.

## Verification

- Research admission guard run [#47559967368](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47559967368) succeeded on the candidate-pipeline update. Its exact-commit check and test step passed: **515 unit tests, 10 skipped**. The skips are documented test cases requiring task-specific openpyxl installation.
- Read-back confirmed the new pipeline, active SPF task, updated queue and wake-up contract are present on main. The queue records one of two substantive cycles used.
- The `.github/workflows` tree SHA remains `80cf2d08a76d5d5fcfecf301bf548c6a8684e21c`, unchanged from baseline. No workflow, bridge command, allowlist or scheduled app automation was modified.
- PR #15 remains open, draft and unmerged, at its existing head `1a72b71cfcfaec5f2dcd83e863bc377e5120298b`.

## What this intervention did not achieve

No new real-data hypothesis backtest was completed. The 2026-12-05 daily empirical target remains missed. The intervention improves continuity and handoff, but it does not prove that the SPF data can be acquired or that the candidate is scientifically viable. The candidate reserve depth remains below target: one candidate is in screening but blocked, three are parked for explicit reasons, and one is closed. Replenish through comparative discovery without promoting parked ideas or weakening the scientific gates.

## Next action

Execute Cycle 2 only if a materially different, already-authorized official acquisition route exists. Otherwise close/park the SPF candidate by its deadline and run comparative discovery to replenish the candidate pipeline. Only after a feature source, target source and novelty review pass may an experiment be preregistered and backtested.
