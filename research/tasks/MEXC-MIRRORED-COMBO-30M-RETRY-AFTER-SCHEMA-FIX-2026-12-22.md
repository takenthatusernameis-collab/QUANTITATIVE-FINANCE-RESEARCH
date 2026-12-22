# Resume MEXC mirrored-combo 30m acquisition after daily-panel schema fix

**Parent simulation:** `research/tasks/MEXC-DAILY-EXTREME-MIRRORED-COMBO-30M-2026-12-22.md`  
**Frozen preregistration:** `research/experiments/20261222-daily-extreme-mirrored-combo-30m/PREREGISTRATION.md`  
**Failed one-time acquisition attempt:** GitHub Actions run [50913964731](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50913964731), issue #156.  
**Status:** BLOCKED — original one-time authorization consumed; fresh owner authorization required before any MEXC request.

## Verified execution failure

The prior one-time authorization passed checkout and all five deterministic tests, then was consumed and pushed to `main` before acquisition. The acquisition process failed locally in `read_signals()` before constructing the MEXC client or sending any network request.

Exact exception:

```
ValueError: daily panel schema mismatch:
['symbol', 'time', 'open', 'high', 'low', 'close', 'vol', 'amount']
```

The canonical pinned daily panel has eight columns, while the collector originally accepted only the six-column subset. The run log confirms:
- source and deterministic preflight: PASS;
- authorization consumption commit: PASS;
- acquisition: FAILED at local input-schema validation;
- artifact upload step: ran but found no files;
- persistence step: skipped;
- **MEXC requests: zero**.

The consumed marker is `data/mexc/acquisition_authorizations/mirrored-combo-30m-20261222.json`, with state `CONSUMED_BEFORE_MEXC_REQUESTS` and workflow run ID `50913964731`. Do not reset, edit back to AUTHORIZED, reuse, or replay this marker/issue.

## Changes already committed

- `research/mexc_mirrored_combo_30m_acquisition.py` now accepts either the exact six-column compact daily schema or the exact canonical eight-column schema with trailing `vol,amount`.
- `research/test_mexc_mirrored_combo_30m_acquisition.py` now includes a regression test using the canonical eight-column schema while preserving the six-column fixture test.

The source and test edits are committed on `main` as:
- source: `3eb03bea4dcbac05fb888a914bf64635a761f112`;
- test: `e84aae49e20473d74d8d405eeafdaa4968cf5faa`.

The edits were read back through the GitHub connector. The local terminal cannot resolve `github.com`, and no post-fix runner execution has yet been verified. Do not claim the new test passed.

## Required continuation

1. Reconcile latest `main` and read back the exact source, tests, authorization record, task and workflow before acting.
2. Execute `py_compile` and the focused unittest module through an already-authorized autonomous runner that does not make MEXC requests. Confirm the new eight-column regression test and all existing tests pass.
3. Independently verify the daily panel's committed manifest and SHA-256 `5c468688311fa8866500e21ca235f864fa5aa9fcebbea919837668470e3e45e3`; verify the collector's signal count, selected symbols and selected-day counts without accessing any 30m endpoint.
4. Inspect the exact acquisition workflow/guard and ensure the new source commit is checked out, the exact date window and official MEXC endpoint are fixed, and the request scope remains only daily-selected gainer/loser symbols. Do not create a new workflow, change any schedule, or broaden symbol scope.
5. **STOP before any MEXC request unless a fresh, separate one-time owner authorization is present, exact, unused, and bound to the corrected source commit and fixed window.** Issue #156 and its consumed marker are not reusable. Do not manufacture or self-issue authorization.
6. If fresh authorization is supplied in a later task, execute at most once through the existing guarded route. Preserve the 1.5-second request-start spacing, bounded retries, Retry-After handling, and immediate stop on HTTP 401/403/451. Record every request attempt and raw response hash.
7. Validate all 30-minute timestamps, per-symbol expected boundary marks, segment failures, missingness, raw member hashes, output hashes, and exact artifact/commit persistence. No interpolation, stale fills, synthetic bars, or daily-to-intraday reconstruction.
8. Only after durable data acceptance may the separate frozen mirrored-combo simulator be implemented/executed. Keep gross and supported net results distinct; no trading or paper trading.

## Fixed boundaries

- No new MEXC request until a fresh owner authorization is explicitly supplied.
- No reuse/reset of the consumed issue #156 marker.
- No changes to schedules, recurring workflows, external automation, bots/accounts, credentials or permissions.
- No live/paper trading, capital deployment, alternate venue, proxy/VPN/IP rotation, or access-control bypass.
- Preserve the frozen simulation and preregistration unchanged.
- Keep source acceptance and historical-universe acceptance `NOT_ESTABLISHED`; the 1,167 active-cross-margin cohort is a current-catalogue survivor cohort, not a historically complete universe.
- Do not create duplicate successor issues. Close this task only after the data gate and independent verification genuinely pass; otherwise record the exact blocker.
