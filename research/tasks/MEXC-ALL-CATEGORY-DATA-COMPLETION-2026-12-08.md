# Next-agent task — finish all-category MEXC data-completion validation

Status READY. Difficulty MEDIUM. Timebox 2 substantive cycles / 3 calendar days.

## Objective
Finish the MEXC data-completion gap after adopting an all-category research universe. Only after every remaining data-quality issue is resolved or conclusively classified, independently tested and published may the next agent create the reusable MEXC data-completion quantitative skill.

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

## Required work
1. Verify on a newly generated artifact that current main's funding_reconciliation_summary produces a true aggregate when all per-symbol funding files reconcile, even if unrelated candle rows fail validation. Preserve the old artifact and its historical manifest.
2. Investigate the 15 instruments with LEADING_GAP_AFTER_KNOWN_OPENING and fewer than 35 bars against the current Trend Quality state and MEXC source evidence. The 11 no-row cases from the Dec 7 artifact are not all still missing: 9 have a current bar in the Dec 8 Trend Quality state and 2 are explicitly no-trade after fresh ticker/zero-turnover checks. Confirm those dispositions, preserve the two no-trade exceptions, and classify the 15 leading gaps as expected session/no-trade, incomplete source history or unresolved. Use targeted official MEXC requests only if existing current evidence is insufficient.
3. Integrate row-level OHLC quarantine into the acquisition pipeline. Preserve raw hashes and exact six-row quarantine. Do not repair/interpolate OHLC. Keep strict failure for malformed envelopes, misaligned arrays, duplicate/out-of-order timestamps or invalid time bounds.
4. Distinguish expected market-session gaps from missing source observations using product/session metadata where available.
5. Update the all-category readiness table and manifest; every catalogue symbol exactly once, with category, quote, readiness tier, latest completed bar, valid-bar count, gaps, funding reconciliation and reason-coded disposition.
6. Run all deterministic tests and the MEXC workflow. Independently inspect the successful artifact; do not claim live API success from offline replay alone.
7. Only after all prior items pass, create the reusable all-category MEXC data-completion skill in repository documentation and link it from README and agent/workflow instructions.
8. Prepare the next hypothesis task using all categories by default; preserve all frozen past experiment cohorts and conclusions.

## Boundaries
No arbitrary category/quote exclusions; no alternate venue substitution; no synthetic bars; no unrelated holdout access; no live or paper trading; no capital or credentials; no recurring workflow or app-schedule changes. The ChatGPT app's scheduled automation must remain unchanged. Stop if MEXC access is restricted; never bypass it.
