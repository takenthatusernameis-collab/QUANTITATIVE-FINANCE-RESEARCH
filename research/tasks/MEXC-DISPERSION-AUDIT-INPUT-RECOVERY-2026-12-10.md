# Successor task — recover already-pinned offline inputs for dispersion audit

**Task ID:** `MEXC-DISPERSION-AUDIT-INPUT-RECOVERY-2026-12-10`  
**Status:** COMPLETED — exact pinned inputs recovered; no empirical outcomes  
**Difficulty:** LOW  
**Start:** 2026-12-10T00:24:30Z  
**Deadline:** 2026-12-11T00:24:30Z  
**Hard cap:** two substantive cycles or one calendar day, whichever occurs first  
**Mode:** repository/artifact recovery only

## Why this task exists

Issue #72 requires an independent numerical audit of the frozen MEXC cross-sectional dispersion forecast. The exact task and manifest are committed, but the current audit environment could retrieve neither the pinned offline panel files nor the prior daily forecast rows. A metadata-only review is insufficient to reconstruct OOS R-squared, QLIKE, log-RMSE, bootstrap, cohort membership or the final-segment sentinel test.

The source manifest is available at:
`research/experiments/20261209-cross-sectional-dispersion-vol-forecast/SOURCE_MANIFEST.json`.

Required immutable identities:
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage CSV SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`

## Objective

Recover the *existing exact bytes* needed by issue #72 from already-created repository objects or retained GitHub artifacts. This is not a new data acquisition task.

Inspect, in order:
1. Current repository tree and Git LFS pointers/objects for the exact panel paths.
2. Existing release assets and already-created Actions artifacts associated with the historical acquisition/research runs.
3. Existing committed compact panel files, source archives or cached artifacts in the repository's own history.
4. Existing conversation/library attachments only if they are clearly the same pinned artifacts and their hashes can be verified.

Do not run MEXC, other-venue, aggregator or external market-data requests. Do not regenerate data from a different source, substitute a newer cohort, infer missing rows, or use a file merely because its name matches.

## Acceptance

For every recovered file:
- record exact origin, artifact/run identifier, byte count and SHA-256;
- verify exact expected hash before parsing;
- verify the 256-symbol digest and required 584-bar outcome cutoff using the original audit task;
- preserve immutable raw bytes and make them available to the next audit agent without changing their content.

If only the raw recovery ZIP is found, verify its hash and determine whether the exact coverage/candle/funding panels can be deterministically rebuilt from that ZIP using already committed code and no external requests. Do not begin model outcome calculations in this task.

## Stop conditions

If exact bytes cannot be found, or a retained artifact is expired/unavailable, stop. Report the exact object searched, attempted retrieval route, returned error/status and missing hash. Do not dispatch any workflow, extend artifact retention, change permissions, create credentials, or perform new market-data acquisition.

## Handoff

Keep issue #72 open. On success, comment with verified artifact locations and hashes, then hand the recovered inputs to issue #72 for the independent numerical audit. On failure, leave #72 blocked and record the precise missing artifact. Do not claim the audit is complete.

## Boundaries

No model fitting, outcome calculation, feature changes, holdout access, new workflows, Actions dispatch, paper/mock trading, live trading, capital deployment, scheduler or external automation changes.
