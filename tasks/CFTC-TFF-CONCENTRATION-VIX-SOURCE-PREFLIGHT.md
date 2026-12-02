# CFTC TFF top-four concentration / VIX — bounded source preflight

- Status: CLOSED — PROVISIONAL_ACCEPTED; separate forecast hypothesis admitted
- Candidate ID: QFR-2026-12-01-CFTC-TFF-TOP4-CONCENTRATION-VIX-RV-01
- Difficulty: LOW
- Start (UTC): 2026-12-01T23:49:35Z
- Maximum substantive cycles: 2
- Cycle 1: [run #46775975366](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46775975366) surfaced an API field-name mismatch; the code was corrected.
- Cycle 2: [run #46776373890](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46776373890) exposed an over-broad commodity-code deduplication rule and a one-return target-window overcount. Both defects were corrected using contract-market identity and the exact five-session return window.
- Final corrected exact-SHA verification: [run #46777107042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46777107042), source commit d591c3b1e6c06e6f3c2770e162e8c6c5f33cd83f; execution COMPLETED, source acceptance PROVISIONAL_ACCEPTED. This was the bounded verification of the corrected cycle-2 implementation, not a new research question or scope expansion.
- Final source manifest: [preflight.json](../reports/generated/cftc-tff-concentration-vix-source-preflight/46777107042/preflight.json), Git blob SHA 8071c0424ec120ecb5bff2c0a2ff561ce0385ea3.
- Final source acceptance: PROVISIONAL_ACCEPTED only. No model or backtest was authorized under this source task; a separate hypothesis ID and preregistration were required and are now committed.

## Final evidence

The final exact-SHA screen verified:

- CFTC TFF Futures Only public API: 32,931 valid rows; zero duplicate report-date/contract keys; zero missing top-four concentration values; 3.9%–100% concentration range.
- 17 annual text archives present; sampled official archive links for 2010, 2015, 2018, 2019, 2023 and 2024.
- 91 unique contract markets after excluding VIX-linked futures and dropping only explicitly mapped constituents when consolidated contracts are present.
- 755 VIX-linked rows excluded; 2,988 constituent rows dropped; 6,084 shared commodity-code groups retained as distinct contract-market identities.
- 574 report dates pass the 156-prior-valid-report warm-up and at-least-10-mature-market rule; median 30 mature markets, minimum 23 and maximum 44.
- Cboe VIX daily close: 3,657 valid unique dates from 2010-07-20 through 2024-12-31; no duplicate dates or invalid rows.
- 571 complete post-lag five-session origins; three mature report dates lack a complete forward target window.

## Acceptance ceiling and limitations

PROVISIONAL_ACCEPTED is the maximum source tier. CFTC's public history is not a complete immutable first-release-vintage archive, CFTC does not publish an exhaustive historical release-date list, and the Cboe VIX historical CSV has no immutable revision log. The eight-calendar-day availability lag is conservative but inferred; known interruption windows and documented corrected dates are excluded, but the public notices may not enumerate every historical delay or correction. Top-four concentration ratios are aggregate shares, not trader identities or evidence of common-fund flows.

The source task is closed. Its manually dispatchable workflow and exact control-PR bridge command were retired after the final verification. The source parser, deterministic tests and all manifests remain in the repository for audit. Any materially changed source, lag, universe or target requires a new candidate identity and separate source-feasibility decision.

No model, backtest, validation/test inspection, ranking or trading claim was performed under this source task.
