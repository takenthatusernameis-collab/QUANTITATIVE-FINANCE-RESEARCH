# Next-agent task — finish MEXC all-category data-completion acceptance

**Status:** PARTIAL — cycle 1 completed; cycle 2 handed to successor task  
**Difficulty:** MEDIUM  
**Timebox:** 2 substantive cycles or 3 calendar days, whichever expires first  
**Starting point:** reconcile the exact current `main` HEAD; do not assume the previous agent's branch or issue state.

## Objective

Close the remaining all-category MEXC data-completion gates with independently inspectable evidence. The previous agent verified the pinned recovery artifact, identified the 15 leading-gap symbols, and found that the current historical-acquisition workflow does **not** implement the README/skill's required at-most-once dispatch sequence. A fresh acquisition was therefore not launched.

## Frozen evidence and parent

- Historical parent run: `47902763003`
- Parent artifact: `16097339015`
- Parent ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- ZIP integrity verified; 2,376 unique members.
- Catalogue: 1,184 unique perpetual contracts.
- Funding rows: all 1,184 per-symbol files exist in the parent ZIP; each row reports `COMPLETED` or `REUSED_VALIDATED`, PASS count reconciliation and zero duplicates.
- The parent manifest's aggregate funding flag is false due to historical implementation bug; do not modify the parent. Recompute from per-symbol files and independently verify the corrected production aggregate on a fresh acquisition.
- Current source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Work completed in the preceding cycle

1. Re-downloaded the exact parent artifact and verified SHA-256 and ZIP integrity.
2. Independently inspected its manifest and coverage schema.
3. Identified the 15 warm-up-insufficient instruments with a nonzero leading gap after the reported opening time:
   `ALNYSTOCK_USDT, CARDS_USDT, CCJSTOCK_USDT, DXCMSTOCK_USDT, ENTGSTOCK_USDT, JNJSTOCK_USDT, NIOSTOCK_USDT, PYBOBO_USDT, QBTSSTOCK_USDT, RITUAL_USDT, SLSSTOCK_USDT, SMTCSTOCK_USDT, USTOCK_USDT, WULFSTOCK_USDT, XYZSTOCK_USDT`.
4. Found that the current workflow `.github/workflows/mexc-historical-data-acquisition.yml` gates issue #39 but does not commit a unique consumed marker or close the issue before its first MEXC request. It also lacks a rerun guard. This violates the README/skill at-most-once sequence.
5. Created issue #56 as a proposed one-time authorization, then closed it unused with state reason `not_planned` after discovering the unsafe workflow. **Issue #56 and its proposed command are permanently consumed/closed and must never be reused. No MEXC request was issued through it.**
6. No new historical acquisition was started. No credentials, external schedule or live/paper trading state was changed.

## Required cycle 1 — classify the 15 leading-gap cases

Use the exact list above. For each symbol:

- Reconcile the parent artifact's first/last candle, valid-bar count, opening time, leading-gap count and product metadata.
- Inspect the most recent available Trend Quality per-instrument candle watermark/state, if accessible through an authorized connected repository or artifact. Distinguish current latest-bar presence from historical continuity; a current bar does not prove that the earlier gap was expected.
- Use authoritative MEXC product/session metadata or dated official MEXC evidence where available. Do not infer a trading session solely from a stock-like symbol or category label.
- Distinguish: `EXPECTED_SESSION_OR_NO_TRADE`, `INCOMPLETE_SOURCE_HISTORY`, and `UNRESOLVED`. Include evidence and confidence for each disposition.
- Do not create synthetic bars, forward-fill, interpolate, infer delisting, or classify a gap as expected merely because the instrument is an equity-like contract.
- Preserve the two explicit no-trade exceptions from the Dec 8 Trend Quality state (`CARTSTOCK_USDT`, `RRCSTOCK_USDT`) as separate catalogue dispositions; they are not members of the 15-symbol list.
- If the required evidence is unavailable, retain `UNRESOLVED` and state precisely what is missing. Do not spend the cycle on repeated unchanged requests.

## Required cycle 2 — repair the dispatch safety gate, then obtain a fresh artifact

### A. Repair and test before authorization

Update `.github/workflows/mexc-historical-data-acquisition.yml` so the owner-only issue-comment route implements the exact at-most-once sequence in `.agents/skills/mexc-data-workflows/SKILL.md`:

1. Exact issue number, title, command, `main` branch, OWNER association and repository-owner login are hard-coded.
2. Run deterministic tests before consuming authorization.
3. Before any MEXC request, create a unique marker for the fixed acquisition window, commit it to `main`, and verify that the triggering commit is still current. Reject if the marker already exists.
4. Close the exact dedicated control issue before the first MEXC request. If marker commit or issue closure fails, stop with zero MEXC requests.
5. Any workflow rerun must fail closed on the existing marker before making requests.
6. Evidence-persistence steps must verify the committed marker and matching run ID, without incorrectly rejecting the expected consumed marker.
7. Keep permissions least-privilege: only `contents: write` and `issues: write` where required. No secrets or new credentials.
8. Add deterministic workflow/guard tests where feasible. Inspect the diff and validate YAML/shell syntax before committing.

Do not reuse issue #39, #44, #45, #46 or #56, their commands or markers. The new issue must be created only after the reviewed workflow fix is on `main`. The repository README already authorizes the owner-only issue-comment dispatch mechanism; use a fresh exact-title control issue, hard-code its number/title/command and fixed date window in a reviewed commit, then post the exact command once as the authenticated repository owner. Never dispatch through arbitrary issue comments or a PR.

### B. Fixed acquisition window

For the new, separately authorized acquisition, use:
- `start_utc=2021-01-01T00:00:00Z` inclusive
- `end_utc=2026-12-09T00:00:00Z` exclusive

The parent artifact remains immutable. The new run is a fresh public MEXC acquisition; do not claim it is an incremental refresh or a historical-universe archive.

### C. Independently inspect the new artifact

Verify all of the following before publishing conclusions:

- GitHub artifact ZIP SHA-256 matches the digest returned by GitHub; ZIP integrity passes.
- Exact unique manifest path is discovered from ZIP member names; do not assume archive-root layout.
- 1,184 catalogue symbols reconcile exactly once to coverage rows, unless the fresh official response changes the count; explain every change.
- Funding files are independently opened and validated for all returned symbols: path, hash, schema, symbol, ordered UTC settlement timestamps, finite rates, row count vs `totalCount`, page count and duplicates.
- Recomputed all-pages funding aggregate is true when every funding file reconciles, regardless of unrelated candle failures.
- Candle files and row-level quarantine ledgers/captures reconcile to hashes, row counts, symbol/time bounds and reason counts. No repairs/interpolation.
- Every source request attempt is logged exactly once; request count matches the manifest.
- Latest completed bar, valid-bar count, internal/leading/trailing gaps and warm-up tier are reason-coded for every catalogue instrument.
- All categories and quote/settlement denominations remain present; execution eligibility is separate from research membership.
- Record artifact/run IDs, commit hashes, timestamps, per-source outcomes, and execution/persistence/source-acceptance/universe-acceptance as separate axes.

A fresh successful run still does not establish historical delisting completeness, historical-universe acceptance, or funding publication/availability timing. Do not promote the skill to FINAL unless every stated gate is actually closed.

## Deliverables

- A per-symbol 15-gap disposition table with evidence and explicit unresolved cases.
- A fresh acquisition artifact plus independently reproducible audit outputs, if and only if the safe dispatch completes.
- Deterministic tests and a reviewed workflow diff for the at-most-once gate.
- Updated all-category readiness report/manifest and evidence links.
- Update `.agents/skills/mexc-data-workflows/SKILL.md` from PROVISIONAL only if every required acceptance gate passes; otherwise keep it PROVISIONAL and list remaining gates.
- Update the existing task, active queue, README pointer (only if needed), and a concise session report.
- Prepare the following research task using all MEXC categories by default. Preserve the already-frozen Daily MAX experiment identity and its fixed 256-contract cohort; do not tune or reopen rejected pair, reversal or momentum experiments.

## Stop conditions and boundaries

- If the workflow safety gate cannot be repaired and tested, do not create a dispatch issue and do not make MEXC requests.
- If the issue marker commits but issue closure fails, stop; do not make MEXC requests.
- If GitHub Actions queues with zero jobs or the platform is unavailable, follow the skill's queue diagnosis; do not repost the command.
- Stop on MEXC 401/403/451 or legal/access restrictions. No proxy, VPN, IP rotation, alternate host/identity or credentials.
- No paper/forward strategy loop, live orders, capital deployment, schedule changes or external automation changes.
- At expiry, close/park only the unresolved data-completion candidate with exact evidence and a single safest re-entry condition. Do not weaken acceptance gates.


## Current run — cycle 1 completed (2026-12-08)

The 15-symbol audit and Trend Quality manifest cross-check are recorded in [the session report](../reports/sessions/2026-12-08/2026-12-08T131800Z_mexc-leading-gap-classification.md).

All 15 remain `UNRESOLVED`. The parent coverage rows confirm their opening times, first/last candle dates, valid-bar counts and positive leading gaps. The Trend Quality `market-data` branch manifest at commit `b10069ee1e29e033a31753e030762b2d360f4cc4` records all 15 as `INSUFFICIENT_HISTORY`, with a latest checked daily bar of 2026-12-07 and no current missing-from-feed count or bootstrap error. That current watermark does not establish continuity or historical no-trade sessions. The separate `CARTSTOCK_USDT` and `RRCSTOCK_USDT` exceptions remain `NO_TRADES_IN_WINDOW`.

No authoritative per-day MEXC trading-session calendar or dated zero-trade evidence covering the 15 leading intervals was found in the accessible records. Therefore no case is classified as expected session/no-trade or incomplete source history. Confidence in UNRESOLVED is high; substantive cause remains unknown.

The current run did not attempt cycle 2. Issue #39 is closed/consumed; issue #56 is closed unused and permanently prohibited. The workflow still lacks the required at-most-once marker/close-before-request gate. No fresh MEXC request was made. Source and historical-universe acceptance remain `NOT_ESTABLISHED`; skill remains PROVISIONAL.

**Successor:** [MEXC-HISTORICAL-ACQUISITION-AT-MOST-ONCE-REPAIR-2026-12-08.md](MEXC-HISTORICAL-ACQUISITION-AT-MOST-ONCE-REPAIR-2026-12-08.md) owns the remaining safety repair and, only if safe, the separately authorized fresh acquisition.
