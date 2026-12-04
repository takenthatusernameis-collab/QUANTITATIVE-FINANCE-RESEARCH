# MEXC funding-crowding source-route correction

**Date:** 2026-12-04 UTC  
**Task:** QFR-2026-12-04-MEXC-PERP-FUNDING-CROWDING-SHOCK-01  
**Disposition:** Discovery update only; candidate remains IDEA — NOT ADMITTED.

## Verified official documentation

The current MEXC Futures integration guide specifies `https://api.mexc.com` as its REST access URL and says public endpoints do not require authorization or signatures. The official change log records the Futures API base-domain change on 2026-01-19. Current endpoint documentation specifies:

- Contract catalogue: `GET /api/v1/contract/detail/country`.
- Funding history: `GET /api/v1/contract/funding_rate/history`, with required `symbol`, `page_num`, `page_size` and maximum page size 1,000.
- Contract response fields include `futureType`, `state`, `quoteCoin`, `settleCoin`, `createTime`, `openingTime`, `makerFeeRate` and `takerFeeRate`.

Sources: [Futures integration guide](https://www.mexc.io/api-docs/futures/integration-guide), [official change log](https://www.mexc.io/api-docs/futures/update-log), [contract info](https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-info), [funding history](https://www.mexc.io/api-docs/futures/market-endpoints/get-funding-rate-history).

## Execution result and limitation

Direct web-interface opens of the exact public endpoints on `api.mexc.com` failed before an HTTP response. This is an access limitation of that route, not a MEXC HTTP rejection and not source acceptance. No inventory, funding row or candle was obtained.

## Decision

This identifies a materially different route for the remaining Cycle 2: a fixed-target, owner-authorized, exact-SHA GitHub Actions runner must test the current documented REST host directly. The old host must not be assumed equivalent. Capture response status, content type, schema, pagination and hashes; validate full catalogue coverage and representative history before any admission decision. No model, backtest, preregistration, private API, credential or account action is authorized.

The active task deadline remains 2026-12-06T04:51:14Z. Cycle 1 remains consumed; Cycle 2 remains available. PR #15 remains open and draft, and no new command or workflow has been added or dispatched in this session.
