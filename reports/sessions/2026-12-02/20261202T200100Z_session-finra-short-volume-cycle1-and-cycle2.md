# FINRA Reg SHO daily short-volume — cycle 1 disposition and cycle 2 handoff

**Timestamp (UTC):** 2026-12-02T20:01:00Z  
**Mainline at opening:** `a610eb88b5b5b20e3f82947889c325896b57af08`  
**Cycle 1 run:** [#46957848310](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46957848310)  
**Persisted manifest:** [preflight.json](../generated/finra-short-volume-source-preflight/46957848310/preflight.json)

## Cycle 1 result

- Exact dispatch bridge [#46957825665](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46957825665) succeeded; target used source SHA `9521bfd2df3445c5dd5da4fd9c11deb644775a0c`.
- Preflight and persistence jobs succeeded; deterministic parser and bridge-contract tests passed.
- 4/7 sample files returned HTTP 200. Dates 2009-08-03, 2013-01-02 and 2018-01-02 returned HTTP 403 with empty bodies. The evidence does not tell whether these were absent objects or a restriction response.
- Four successful dates (2020-03-16, 2023-08-01, 2025-01-02, 2026-11-30) yielded 8,205, 9,847, 10,347 and 12,376 distinct symbols, respectively. All had expected headers, zero duplicate day/symbol keys, zero volume-hierarchy violations and no unknown market codes.
- One nonconforming row/date mismatch appeared on every available sample. First cycle counted it invalid; second cycle adds a value-free classification. No raw source body, security-level row or identifier was stored.
- Manifest disposition: execution COMPLETED; source NOT_ACCEPTED; candidate IDEA_NOT_ADMITTED; model and backtest NOT_RUN.

## Cycle 2 design

Test 2019-01-02, 2019-12-31, 2020-01-02, 2021-01-04, 2022-01-03, 2024-01-02 and 2026-11-30. These observations locate the potential archive boundary without re-running the same older dates. Enhance the parser to report only counts of date-only/non-security rows and symbol-missing rows carrying market/volume fields; never emit cells or symbols. If a row has substantive fields but no symbol or mismatching trade date, it remains invalid. A truly date-only/non-security trailer is counted separately and not presented as a symbol row.

## Hard conclusion

No historical coverage/completeness guarantee, immutable first-publication timestamp or revision/correction chronology has been established. FINRA's documented API is rolling 12-month data only; the separate CDN archive pattern is not proof of complete history. Research-use and redistribution terms remain unresolved. Regardless of cycle 2 sample success, source acceptance remains NOT_ACCEPTED until these gates are independently supported. No model or backtest is authorized. The LOW timebox began 2026-12-02T19:55:29Z and expires 2026-12-04T19:55:29Z, with two substantive cycles maximum; cycle 1 is complete, cycle 2 is the final allowed source screen.
