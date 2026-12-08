# Next-agent task — finish all-category MEXC data-completion validation

Status IN PROGRESS — production hardening merged; historical gap classification and fresh historical-artifact verification remain open. Difficulty MEDIUM. Timebox 2 substantive cycles / 3 calendar days.

## Objective
Finish the MEXC data-completion gap after adopting an all-category research universe. The repository already contains a provisional MEXC data-workflows skill; the next agent must keep it clearly marked provisional until every remaining data-quality issue is resolved or conclusively classified, independently tested and published, then update/finalize it and link it from the agent-facing entry points.

## Frozen policy
- Include every instrument in the official MEXC catalogue for the product type under study, regardless of category or quote/settlement currency. No crypto-only or USDT-only default.
- Category metadata is descriptive; retain unknown categories.
- Current pinned pipeline is perpetual contracts. Do not claim it represents all spot listings; spot acquisition is separate.
- Keep product mechanics distinct. Do not mix spot/perpetual returns or cash flows without a preregistered economic conversion.
- 35 completed daily bars is a model-specific warm-up, not universe membership. Short-history assets remain in the catalogue.
- Do not impose a 24/7 continuity rule on equities, ETFs, commodities or other assets with different sessions.

## Pinned evidence
- Artifact run 47902763003, artifact 16097339015, ZIP SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6.
- Catalogue: 1,184 active perpetuals; quote counts USDT 1,112, USDC 41, USD1 21, USD 10.
- Audit report: reports/sessions/2026-12-08/2026-12-08T125000Z_mexc_all_category_data_readiness.md.
- Reproducer: research/mexc_data_completion.py; tests: research/test_mexc_data_completion.py.
- After conservative salvage: 1,088 ready for 35-bar warm-up; 85 warm-up-insufficient; 11 no candle history.
- 22 internal-gap symbols and 55 leading-gap-after-opening symbols remain explicit diagnostics. Among the 85 warm-up-insufficient rows, 15 have a leading gap after reported opening.
- The two original OHLC failures are salvaged from exact captured raw responses: 232 valid/5 quarantined bars for ANTHROPIC_USDT; 261 valid/1 quarantined for SNDKSTOCK_USDT.
- All 1,184 per-symbol funding rows have a file present, COMPLETED/REUSED_VALIDATED status, PASS reconciliation, reported count equality and zero duplicates. The original false manifest flag came from source commit d3f4b3c, where it was incorrectly tied to all-data failures (including candle failures). Current main has already corrected this with funding_reconciliation_summary(coverage), independent of candle outcomes; the existing test test_funding_page_reconciliation_is_independent_of_candle_failures covers it. Verify the corrected aggregate on a newly generated artifact.
- Trend Quality run 48026109865 (Dec 8) checked 1,171 cross-margin/API-eligible perpetuals with zero API failures, zero missing tickers and zero missing latest bars. Two current no-trade symbols were explicitly recognized: CARTSTOCK_USDT and RRCSTOCK_USDT. The 13 difference from the 1,184 catalogue is 8 apiAllowed=false and 5 isolated-only contracts; retain all 13 in the factory research catalogue but mark execution eligibility separately.

## Work already completed in the preceding cycle

- README now specifies all MEXC categories and quote/settlement denominations as the default research scope for the declared product type; API/margin execution eligibility is separate.
- Added all-category readiness reproducer and tests; CI run 48046516232 passed 35 existing acquisition tests, 5 new readiness tests, exact artifact SHA verification, and pinned-artifact reproduction.
- The two OHLC validation failures were recovered by quarantining six bad rows while preserving 493 valid rows.
- Funding aggregate discrepancy was traced to legacy source commit d3f4b3c; current main uses the independent funding reconciliation helper and has a regression test.

## Latest production-hardening changes (2026-12-08)

- Compared the actual Trend Quality MEXC public client with this collector. Factory request pacing was raised from 0.13s to a lock-guarded 1.5s, matching Trend Quality. Retry budget is four retries after the initial request; 429 backoff starts at 60s, other transient failures at 3s, with exponential growth and Retry-After seconds/HTTP-date support. MEXC application response code 510 is also treated as a rate-limit retry even when HTTP status is 200; HTTP access denials remain fail-closed. Provenance for failed-then-successful requests remains exactly-once and regression-tested.
- Row-local numeric/OHLCV violations are now quarantined in the production acquisition path. Valid rows in the same structurally valid response are preserved; raw-response capture hashes, quarantine file hashes, row indices, timestamps and reason codes are recorded. No price repair/interpolation. Malformed envelopes, array misalignment, duplicate/out-of-order timestamps and invalid time bounds remain fatal.
- Resume now verifies and copies the row-quarantine ledger and bounded raw-response captures, checking symbol, time bounds, reason counts, row counts, paths and SHA-256 before reuse.
- Manifest funding reconciliation now independently opens every persisted funding file and checks file hash, path, schema, symbol, ordered settlement timestamps and UTC text, finite funding rates, row count vs totalCount and totalPage vs page size. Candle failures do not affect funding acceptance.
- Added deterministic tests for mixed valid/quarantined candles, all-rows-quarantined failure, raw-evidence persistence across resume, tamper rejection, concurrent client pacing, Retry-After parsing/backoff and persisted funding-file integrity.
- Commits: 1f11c621b600fd7efbd2c2b67f2a31c377785361 (resume quarantine), 9ff7709976f01365885b2a2e78910ab499f21d0d (retry concurrency test), ea5978aafcdf4e2a9ef3c60dd672907e907cf72e (funding artifact verification/retry parity), b0c38ff62f16629326452c14a4e37856ad5aedca (funding settlement timestamp reconciliation), 1b6f45790b4fa29deb57d07ccebe247ef7f5dd5c (application-level 510 retry), bf284e92fa6bad5b7e34dc6928f5e3d4fdaaf813 (final regression assertion), 442d3da61c6517b0968a64cd2b5ef9811904814e (provisional skill update), ab0923f4b0a97e7518f398ee76b4df07c424d8b0 (README policy update).
- Latest CI run 48052100746 completed successfully: 41 acquisition tests, 5 all-category readiness tests, pinned artifact replay and prior-artifact integrity. Point-in-time catalogue snapshot workflow 48052100590 also completed successfully; it performed read-only catalogue capture and append-only snapshot persistence, not a historical backfill or trading. Earlier successful verification is retained in run 48051382999.
- The skill at .agents/skills/mexc-data-workflows/SKILL.md remains explicitly PROVISIONAL. The pinned recovery artifact from run 47902763003 is unchanged; no new historical acquisition was dispatched by this hardening pass.

## Required work
1. Still open: run a new, authorized historical MEXC acquisition and independently inspect the resulting artifact. Confirm the production manifest's on-disk funding audit returns true when all funding files reconcile even if unrelated candle failures exist. Current offline tests now verify this file-level logic and candle-failure independence, but are not a substitute for a newly generated historical artifact. Preserve the old artifact and its historical manifest.
2. Investigate the 15 instruments with LEADING_GAP_AFTER_KNOWN_OPENING and fewer than 35 bars against the current Trend Quality state and MEXC source evidence. The 11 no-row cases from the Dec 7 artifact are not all still missing: 9 have a current bar in the Dec 8 Trend Quality state and 2 are explicitly no-trade after fresh ticker/zero-turnover checks. Confirm those dispositions, preserve the two no-trade exceptions, and classify the 15 leading gaps as expected session/no-trade, incomplete source history or unresolved. Use targeted official MEXC requests only if existing current evidence is insufficient.
3. Production row-level OHLCV quarantine is implemented and deterministic tests pass. On a new acquisition artifact, independently verify real response captures and quarantined rows. Preserve raw hashes and the exact six-row historical quarantine from the pinned recovery evidence; do not repair/interpolate OHLC. Keep strict failure for malformed envelopes, misaligned arrays, duplicate/out-of-order timestamps or invalid time bounds.
4. Distinguish expected market-session gaps from missing source observations using product/session metadata where available.
5. Update the all-category readiness table and manifest; every catalogue symbol exactly once, with category, quote, readiness tier, latest completed bar, valid-bar count, gaps, funding reconciliation and reason-coded disposition.
6. Run all deterministic tests and the MEXC workflow. Independently inspect the successful artifact; do not claim live API success from offline replay alone.
7. The reusable MEXC data-workflows skill already exists but was present before all acceptance gates were closed. It has been corrected to match the tested collector and marked PROVISIONAL. Do not promote it to final status until items 1, 2, 4, 5 and 6 are closed. Then align README and agent/workflow instructions and record evidence.
8. Prepare the next hypothesis task using all categories by default; preserve all frozen past experiment cohorts and conclusions.

## Explicit unresolved gates

- The 15 leading-gap instruments among warm-up-insufficient perpetuals remain unresolved as expected session/no-trade vs incomplete source history. Do not classify by asset label alone. Without authoritative per-contract session metadata or source evidence, retain a reason-coded unresolved disposition.
- The current `mexc-point-in-time-universe` workflow is a read-only current-catalogue snapshot. It does not create historical candles/funding; successful runs do not close historical-source acceptance.
- A newly generated historical acquisition artifact is required to prove that the production collector and the on-disk funding audit operate correctly against live public responses. It was not dispatched in this hardening pass.
- Trend Quality's ongoing market-data store uses incremental per-instrument candle watermarks. The factory collector remains a bounded one-time historical/recovery acquisition and does not yet implement that ongoing incremental refresh model. Do not silently activate or schedule one; before claiming full parity for a continuously updated factory dataset, design and test per-instrument watermarks/checkpoints as a separately reviewed and authorized capability.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Boundaries
No arbitrary category/quote exclusions; no alternate venue substitution; no synthetic bars; no unrelated holdout access; no live or paper trading; no capital or credentials; no recurring workflow or app-schedule changes. The ChatGPT app's scheduled automation must remain unchanged. Stop if MEXC access is restricted; never bypass it.
