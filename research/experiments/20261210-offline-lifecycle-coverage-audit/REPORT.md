# MEXC offline lifecycle and coverage evidence audit

**Task:** `MEXC-OFFLINE-LIFECYCLE-COVERAGE-EVIDENCE-AUDIT-2026-12-10`  
**Observed:** 2026-12-10  
**Disposition:** Evidence reconciled; source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Executive finding

The committed evidence supports a symbol-level reconciliation of the pinned 256-contract survivor cohort, the 1,184-symbol recovery coverage set, the later 1,180-symbol acquisition coverage set, and the 1,101-symbol parsed-announcement event coverage. It does **not** support a complete point-in-time MEXC listing/delisting history.

The resulting table contains **1,186 exact symbol identities**, the union of 1,184 and 1,180 acquisition-coverage rows. It preserves source-set differences and missing states rather than normalizing aliases or treating absence from one source as proof of non-membership.

## Evidence inputs and identity

| Evidence | Count / identity | Status |
|---|---:|---|
| Recovery acquisition coverage, run 47902763003 | 1,184 symbols | SHA-256 verified against manifest |
| Later acquisition coverage, run 48133793141 | 1,180 symbols | SHA-256 verified against manifest |
| Parsed announcement symbol coverage | 1,101 symbols | SHA-256 verified against reconciliation manifest |
| Frozen cohort | 256 symbols | Exact sorted-symbol digest verified |
| Joined symbol table | 1,186 rows | Deterministic exact-string union |

The 256-symbol cohort is present in both acquisition-coverage sets. The 1,184-to-1,180 difference is not explained by the available committed evidence:

- Earlier coverage only: `CARTSTOCK_USDT`, `FTAISTOCK_USDT`, `GPNSTOCK_USDT`, `MTZSTOCK_USDT`, `RRCSTOCK_USDT`, `TSNSTOCK_USDT`.
- Later coverage only: `BSTOCK_USDT`, `MODSTOCK_USDT`.

No cause (listing, delisting, contract migration, catalogue response variation or acquisition behavior) is inferred.

The later 1,180-record catalogue is represented in the committed acquisition manifest and coverage file, but its raw `contract_detail` response and raw catalogue snapshot are not committed alongside those files. The earlier recovery's `catalogue_snapshot_manifest.json` is committed, but its referenced raw catalogue snapshot is not in the committed recovery directory. The table is therefore a reconciliation of **committed acquisition-coverage evidence**, not a claim that both raw catalogue payloads were independently re-parsed in this run. The four committed compressed universe-snapshot files were inventoried through the reconciliation manifest (four files, 1,184 records each, 192-second span), but their per-symbol rows were not independently decompressed and joined to this table in this run. Exact per-snapshot membership crosswalk therefore remains unverified.

## Pinned 256-contract cohort

- 256/256 symbols occur in both acquisition-coverage sets.
- 229/256 have no MEXC `openingTime` in the later coverage record.
- 196 have a leading gap while `openingTime` is unknown; 33 have no reported leading gap.
- Zero have a leading gap after a known opening time.
- Zero have an internal candle gap in the later coverage.
- Zero have a parsed symbol row in the announcement event-coverage output.

The lack of a parsed event row is **not** evidence that the instrument was never listed, never delisted, or remained continuously eligible. The cohort remains a current-catalogue survivor cohort with unresolved historical membership.

## Later 1,180-symbol acquisition coverage

| Diagnostic | Result |
|---|---:|
| Missing/invalid openingTime | 297 |
| Leading gap after known openingTime | 55 |
| Leading gap while openingTime is unknown | 253 |
| Symbols with internal candle gaps | 24 |
| Symbols with quarantined candle rows | 2 |
| Quarantined candle rows | 6 |
| Symbols with no candle rows | 2 |
| Funding page/count reconciliation failures | 0 |
| Funding rows | 1,812,557 |

All 1,180 funding sources are marked complete and page/count reconciled in the later manifest. However, the endpoint does not supply publication/availability timestamps; settlement time must not be used as a signal-availability timestamp.

The six invalid OHLC rows remain quarantined (five for `ANTHROPIC_USDT`, one for `SNDKSTOCK_USDT`). The two no-candle symbols are `MODSTOCK_USDT` and `BSTOCK_USDT`. No price is repaired or interpolated.

The 55 known-opening leading gaps are not classified as expected session/no-trade or incomplete history: the committed evidence does not provide authoritative per-instrument trading-session calendars or dated zero-trade observations for those missing intervals. The 253 gaps with unknown opening times are not classifiable.

## Announcement archive and event reconciliation

The MEXC English announcement index reports 288 retrieved pages and 28,701 unique article URLs, published from 2018-03-31 through 2026-12-07. It contains 7,044 futures-related title candidates (2,690 possible listings, 488 possible delistings and 3,866 other futures-related review candidates). This is a finite reported index, not a formal guarantee of complete historical notice retention.

The article-level reconciliation produced:

- 1,392 confirmed pair-event inputs, deduplicated to 1,388 events across 1,101 symbols.
- 1,142 derived intervals: 245 bounded, 718 left-censored and 179 right-censored.
- 694 symbols with left-censored intervals, 179 with right-censored intervals, and 244 with bounded intervals.
- Seven symbols with observed relisting events.
- One ambiguous event sequence and zero explicit sequence conflicts.
- 2,475 unresolved/review articles.

Snapshot corroboration is materially insufficient:

- 141 listing events have a post-event perpetual snapshot.
- Zero delisting events have a pre-event perpetual snapshot.
- 13 delisting events have only a post-event snapshot, which is not confirming evidence.
- 1,234 event records have no relevant snapshot.

The committed universe-snapshot manifest contains four snapshots, each reporting 1,184 instrument records, but all four observations are clustered between 2026-12-07 15:53:14Z and 15:56:26Z—a span of only 192 seconds. This is not a daily historical eligibility ledger and cannot corroborate delistings occurring before that cluster.

OpeningTime comparisons in the event reconciler show 101 matches within 60 seconds, 23 additional comparisons close within one hour, and one disagreement over one hour. These are corroboration diagnostics, not grounds to overwrite either source.

## Acceptance decision

| Axis | Decision | Reason |
|---|---|---|
| Offline audit execution | COMPLETED | Committed inputs reconciled |
| Evidence persistence | PERSISTED | Per-symbol table, summary, code, tests and report committed |
| Source acceptance | `NOT_ESTABLISHED` | Finite index, incomplete raw catalogue persistence, unresolved coverage and availability |
| Historical-universe acceptance | `NOT_ESTABLISHED` | Narrow snapshot cluster, 297 missing opening times, censoring, no pre-event delisting corroboration |
| Funding availability timing | UNKNOWN | Endpoint supplies settlement time, not publication time |

No eligibility interval is promoted to complete historical membership. No source or historical-universe acceptance status is upgraded.

## Reproducibility and boundaries

The deterministic builder pins the three CSV SHA-256 inputs and exact 256-symbol digest, rejects duplicate/blank symbol identities, uses exact symbol strings (no alias normalization), preserves absent event rows as unknown, and writes a sorted 1,186-row CSV plus summary. Ten local unit tests passed. The full builder was not executed against a local clone of the complete repository in this run; the committed table was produced by joining the exact fetched committed CSV/JSON contents. The four compressed snapshot files were not decoded, so the per-snapshot symbol-level crosswalk is an explicit outstanding acceptance item. The builder is included so a subsequent repository checkout can regenerate and verify the same output.

No strategy or forecast outcomes were calculated. No MEXC or other-venue requests, workflow dispatches, workflow edits, future captures, paper/mock trading, live orders, capital deployment, credential access, or external automation changes occurred. No candle-panel outcome indices 584–730 were read or parsed.
