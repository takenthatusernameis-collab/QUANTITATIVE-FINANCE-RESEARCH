# Mirrored-combo 30m acquisition attempt — schema blocker

**Date:** 2026-12-22  
**Run:** [50913964731](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50913964731)  
**Authorization issue:** [#156](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/156)  
**Successor:** [#157](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/157)

## Reconciliation

The current README's active new simulation is the frozen daily-extreme mirrored Futures Combo design in `research/tasks/MEXC-DAILY-EXTREME-MIRRORED-COMBO-30M-2026-12-22.md` and `research/experiments/20261222-daily-extreme-mirrored-combo-30m/PREREGISTRATION.md`. The older Sortino 366×366 retry in issue #154 remains parked; its 1,830-date gate and no-new-request restrictions were not relaxed.

The mirrored-combo task requires native MEXC Min30 data and explicitly prohibits synthesizing intraday prices from daily bars. Issue #156 is a separate one-time owner authorization for the exact 2021-01-01 inclusive to 2026-12-10 exclusive window and selected-symbol-only scope.

## Run evidence

Run #50913964731:
- Checkout of exact authorization commit: PASS.
- Python compilation and five focused tests: PASS.
- One-time authorization consumed and pushed before any MEXC request: PASS; marker commit `d1f2fbfe`.
- Acquisition: FAILED before MEXC client construction.
- Exact failure: `read_signals()` rejected canonical daily-panel columns `symbol,time,open,high,low,close,vol,amount` because it accepted only the six-column subset.
- Artifact upload step ran but found no files; persistence was skipped.
- **No MEXC request was made.**

The marker `data/mexc/acquisition_authorizations/mirrored-combo-30m-20261222.json` is now `CONSUMED_BEFORE_MEXC_REQUESTS`, with workflow run ID `50913964731`. It must not be reset or reused.

## Corrective code changes

The collector now accepts exactly either the six-column compact schema or the canonical eight-column schema. A regression test using the eight-column schema was added. These changes were committed as:
- `3eb03bea4dcbac05fb888a914bf64635a761f112` — source;
- `e84aae49e20473d74d8d405eeafdaa4968cf5faa` — regression test.

Both files were read back through the GitHub connector. Post-fix tests were not run: no GitHub push-triggered run was returned for these commits, and the local terminal could not resolve github.com (`git ls-remote` exit 128, DNS failure). No test pass is claimed for the new regression.

## Decision and handoff

The original one-time authorization is consumed, so no retry is permitted. A new task has been prepared in issue #157. It first requires focused test execution through an already-authorized runner without MEXC requests. Any future MEXC acquisition requires a fresh, separate owner authorization bound to the corrected source commit and exact window.

No schedule, workflow configuration, bot/account setting, live/paper trading or capital deployment was changed. The frozen simulation and preregistration remain unchanged. Source and historical-universe acceptance remain `NOT_ESTABLISHED`; no strategy result or alpha claim exists.
