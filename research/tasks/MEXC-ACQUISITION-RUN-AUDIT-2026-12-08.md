# Successor task — monitor and independently audit the one-time MEXC acquisition

**Task ID:** `MEXC-ACQUISITION-RUN-AUDIT-2026-12-08`  
**Status:** READY — acquisition already dispatched; monitoring/audit only  
**Difficulty:** MEDIUM  
**Timebox:** one substantive cycle or 2 calendar days, whichever expires first  
**Starting main HEAD:** `477af8e9b1d109c02ee0da0dee1dcd97e8313769`  
**Acquisition run:** `48133793141`  
**Job:** `147716719858`  
**Triggering SHA:** `39845f89138f63e844fe29a6de420606a4a2a9e3`  
**Consumed issue:** #59 — closed/completed  
**Consumed marker commit:** `4bd1ad21b10cf72d68bb2edd23f7686a21a43150`  
**Marker path:** `data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json`

## Objective

Monitor the already-running one-time MEXC public perpetual acquisition for the fixed window 2021-01-01T00:00:00Z inclusive through 2026-12-09T00:00:00Z exclusive. When it finishes, independently audit the exact uploaded artifact and persisted evidence, classify execution and evidence status, and prepare the next research handoff.

**This task is not permission to dispatch, rerun, restart, or repeat any MEXC acquisition.** The exact owner command was posted once and issue #59 was closed before the first MEXC request. The consumed marker is permanent.

## Frozen boundaries

- Never post another issue comment, create a replacement issue, reuse issue #59, or rerun/retry workflow run `48133793141`.
- Do not delete, overwrite or bypass the consumed marker.
- Do not make any new MEXC request or use another venue, alternate host, proxy, VPN, IP rotation, identity or credentials.
- Do not repeat the 15-symbol leading-gap classification. All 15 cases remain UNRESOLVED unless new dated primary evidence is already present in the acquired artifact.
- Parent artifact `16097339015`, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`, is immutable.
- No paper/forward strategy loop, live orders, capital deployment, new credentials, new workflow or external automation/schedule changes.
- Do not start a strategy backtest in this data-completion task.

## Step 1 — monitor the existing run

1. Fetch run `48133793141` and job `147716719858`; inspect status, conclusion, attempt, branch and triggering SHA.
2. If jobs exist, inspect step status and logs. Identify the first failing step.
3. If the run is queued with zero jobs, follow the repository skill's queue diagnosis. Do not repost the command, dispatch another workflow or create a substitute runner.
4. If acquisition is still running, leave it running and checkpoint only its observed state. Do not cancel it merely because this task's timebox is short.
5. Confirm issue #59 remains closed and marker commit remains on `main`.

## Step 2 — inspect artifact and persistence

Only after the run reaches a terminal state:

- List artifacts for this exact run; record artifact ID, name, size, expiry, digest (if returned) and upload conclusion.
- Download the artifact once. Verify ZIP SHA-256 against GitHub's returned digest when available and run ZIP integrity checks.
- Discover the manifest's unique internal archive path from ZIP members; do not assume the manifest is at archive root.
- Check whether compact manifest, coverage and request provenance were committed under `data/mexc/acquisition_manifests/48133793141/`.
- If acquisition completed but persistence failed, repair persistence only from the uploaded artifact. Never reacquire market data.
- If no artifact exists or the artifact is incomplete, report the exact missing evidence and stop. Do not retry acquisition.

## Step 3 — independent artifact audit

If an artifact exists, verify independently:

1. Parent/run/source commit identities, fixed window and marker/run/issue identity.
2. ZIP digest, integrity and unique member names; safe extraction with path traversal protection.
3. Full MEXC contract catalogue and unique symbols, preserving all categories and quote/settlement denominations; do not apply crypto-only or USDT-only filters.
4. Catalogue-to-coverage one-to-one reconciliation; explain any change from the pinned 1,184 contracts.
5. Every funding file: path, hash, schema, symbol, ordered UTC settlement timestamps, finite rates, row count vs `totalCount`, page count and duplicates. Recompute funding aggregate independently of candle status.
6. Every candle file: path, hash, schema, row count, symbol/time bounds, strict OHLC invariants, timestamp order and duplicate checks.
7. Quarantine captures and ledgers: hashes, row indices, timestamps, reason counts and raw-response integrity. No price repair or interpolation.
8. Request provenance: every actual request attempt exactly once; reconcile manifest request count with `request_attempt` events. Validation-failure events remain separate.
9. Per-symbol latest bar, valid-bar count, internal/leading/trailing gaps and warm-up tier; reason-code expected non-trading periods separately from unexplained gaps.
10. Funding settlement event time is not publication/availability time. Do not use funding as a predictive feature.
11. Catalogue membership at the retrieval date does not establish historical listings/delistings or full historical universe completeness.

Keep execution, evidence persistence, source acceptance and historical-universe acceptance as separate status axes. A completed workflow or valid artifact does not automatically mean source or universe acceptance.

## Step 4 — disposition

- If acquisition is completed and artifact is persisted, publish the independently reproducible audit and update the readiness report.
- If acquisition completed but persistence failed, repair from the artifact only and document both statuses.
- If partial/failed, preserve all available evidence and state exact failure scope.
- Keep source acceptance and historical-universe acceptance `NOT_ESTABLISHED` unless every required point-in-time and source gate is independently proven.
- Keep the 15 prior leading-gap instruments UNRESOLVED absent dated primary evidence; a latest watermark alone is not continuity evidence.
- Keep the data-workflows skill PROVISIONAL unless all acceptance gates close.

## Step 5 — handoff

Create a concise session report with run/job/artifact IDs, timestamps, commit SHAs, hashes, row counts, source failures, gaps, test results and all four status axes.

After the data-completion work is concluded, hand off the existing offline research task `research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md` as a separate task if still eligible. That task is restricted to its pinned 256-contract current-catalogue survivor cohort and offline data; it is not a full-universe result. Do not tune or reopen rejected pair, reversal or momentum experiments.

## Stop conditions

If the acquisition remains active, only monitor/checkpoint. If the run fails, do not rerun. If the artifact is unavailable or incomplete, record exactly what cannot be audited and stop. No additional MEXC request is permitted under this consumed authorization.
