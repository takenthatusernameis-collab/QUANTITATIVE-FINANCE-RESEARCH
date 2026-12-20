# Sortino 366×366 chronological walk-forward — conditional retry

**Parent no-go:** [issue #146](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/146)  
**Conditional continuation:** [issue #154](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/154)  
**Pinned source:** run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Current feasibility decision

The exact pinned archive contains 1,800 daily observations from 2022-01-04 through 2026-12-08. A conservative complete design for every lookback/holding pair 1–366 requires at least 1,830 daily observations:

- 366 observed daily returns for the maximum signal lookback;
- two complete, sequential, non-overlapping 366-day training holding blocks before the first test fold (732 training return observations);
- two sequential, non-overlapping 366-day OOS test windows (732 test return observations).

Total necessary lower bound: **366 + 732 + 732 = 1,830 daily observations**. The pinned archive is 30 observations short before accounting for per-symbol ragged histories, invalid bars, or any additional purge needed by actual position timestamps. This is a necessary, not sufficient, condition.

The two-training-block minimum is a conservative pre-outcome design safeguard: a single 366-day training block gives the longest-holding configurations only one annual outcome and makes training selection too fragile. Do not relax this gate merely to produce a result.

## Resume gate

On a future activation, inspect only already-authorized, already-pinned repository archives or artifacts. Do not make new MEXC requests, API probes, future captures, or workflow dispatches.

Proceed only if one existing archive:
1. Contains at least 1,830 consecutive daily dates.
2. Preserves the exact 1,180-contract source cohort and all existing category/denomination distinctions.
3. Passes archive SHA-256, ZIP CRC, all member-hash, catalogue/cohort identity, per-symbol history and coverage checks.
4. Supports two full non-overlapping 366-day OOS return windows and two full training holding blocks after the 366-day lookback warm-up, with no position crossing a fold boundary.

If any condition fails, record exact counts and hashes and leave this task parked. Do not create another successor task.

## Execution if the gate passes

1. Freeze exact fold dates, expanding training, training-only objective/tie-break, eligibility, strict position-aware purge/embargo, uncertainty method, multiplicity treatment, and all metric definitions before reading OOS outcomes.
2. Run all 133,956 configurations at each fold using the existing authorized runner path. Preserve the existing strategy mechanics and exact source cohort.
3. The primary result must concatenate only returns from each fold's training-selected configuration. Keep the descriptive full-grid OOS ranking separate and label its 133,956-way selection bias.
4. Keep the existing full-sample and single-holdout files immutable. Publish a separate versioned walk-forward result bundle.
5. Add temporal-leakage, boundary, purge/embargo, incomplete-block, tie-break, NAV-exhaustion and cardinality tests.
6. Independently reproduce selected fold paths and material ranking rows from raw archive members.
7. Update registry/leaderboards/README only after genuine runner, reproduction and validator acceptance.

## Fixed boundaries

No new MEXC requests, workflow configuration/permission changes, workflow_dispatch, schedule/cron or external automation changes, human-operated steps, trading, paper/mock simulation, capital deployment, credentials, proxy/VPN/IP rotation, or protected 256-panel indices 584–730.

Keep source and historical-universe acceptance `NOT_ESTABLISHED`. Do not claim validated/promotable trading alpha. A documented no-go remains the correct result whenever the pinned-data gate fails.
