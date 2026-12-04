# Active Queue

Last updated: 2026-12-04T18:12:04Z

## Active

The MEXC source-feasibility task is active. Cycle 1 is consumed by official documentation, literature and execution-route reconciliation; no endpoint data has been accepted.

## Next session target

**[MEXC perpetual funding-crowding strategy research](MEXC-PERP-FUNDING-CROWDING-RESEARCH.md)**

- Status: ACTIVE — CYCLE 1 CONSUMED; candidate remains IDEA / NOT ADMITTED.
- Objective: start research of one falsifiable cross-sectional strategy candidate that can be tested on the complete MEXC-listed perpetual universe.
- Cycle 1 outcome: official endpoint contracts, literature and API fee schedule reviewed; actual MEXC GETs could not be executed from this environment. A 2026-12-04 review confirmed the current official REST base is `https://api.mexc.com` (base-domain change dated 2026-01-19); exact endpoint opens still fail before HTTP response here. This is an execution-route blocker, not an HTTP source rejection. Cycle 2 should test this materially distinct host through a fixed-target, owner-authorized exact-SHA runner route. See [route correction](../reports/sessions/2026-12-04/2026-12-04T090900Z_session-mexc-rest-host-route-correction.md).
- Runner fallback implementation: the fixed-target `.github/workflows/mexc-perp-source-preflight.yml` and exact owner command `/qfr-preflight-mexc-perp-market-data-source` are being added to the existing PR #15 bridge. The one-shot workflow checks only official public GET endpoints on an Actions runner, pins and verifies the triggering main SHA, preserves raw responses as a 30-day artifact and keeps source acceptance `NOT_ACCEPTED`. This consumes the remaining Cycle 2 only when the exact command is dispatched; no third attempt is permitted.
- Primary candidate: a contract-specific funding-rate shock, tested for incremental next-funding-interval return information beyond recent momentum and volatility.
- Timebox: LOW; started 2026-12-04T04:51:14Z; deadline 2026-12-06T04:51:14Z; maximum two substantive cycles total. Do not spend the remaining cycle on unchanged retries.
- Completion: either (a) sources, point-in-time universe construction and costs pass, and a frozen preregistration is prepared before any performance-result inspection; or (b) the route is closed with an evidence-backed INCONCLUSIVE/INFEASIBLE disposition and a materially different next route.
- No model implementation, performance backtest, live trading, private API calls, credentials, or MEXC account configuration is authorized by this handoff.

## Current task checkpoint

- Started 2026-12-04T04:51:14Z; hard deadline 2026-12-06T04:51:14Z; Cycle 1 consumed.
- Direct API URL opens against the current documented host `api.mexc.com` returned an internal access error before an HTTP response; no MEXC endpoint response, catalogue count, funding history or OHLCV observation was obtained. Legacy-host probes, if any, do not establish reachability of the current host.
- PR #15 remains open/draft and its inspected allowlist contains no MEXC command. No MEXC runner workflow was identified. No arbitrary dispatch, private API, credential or account action was attempted.
- Latest located API fees: 0.06% maker / 0.08% taker from 2026-06-01 08:00 UTC, excluding Innovation Zone pairs. Four fills for a two-leg open/close imply fee-only 0.24% maker or 0.32% taker per leg notional, before spread, impact and funding.
- Literature overlap is substantial; generic funding-rate ranking is not a sufficient novelty claim.
- Daily backtest KPI not met in this run; only active assignment is unadmitted source feasibility, so no backtest is authorized.

## Most recent closure

| Task | Disposition | Evidence |
|---|---|---|
| Fresh hypothesis discovery — ECB BLS country-level credit-standard dispersion | CLOSED — INCONCLUSIVE/INFEASIBLE for the exact source route. Two permitted exact-SHA target runs (#47182460825 and #47183208097) both returned HTTP 400. Source acceptance was not established; candidate remains IDEA — NOT ADMITTED. No model or backtest was run. No third run is permitted under this task. | [Final API/key and vintage diagnosis](../reports/sessions/2026-12-04/2026-12-04T015500Z_session-ecb-bls-rest-key-and-vintage-history-diagnosis.md). The suspected duplicated flow prefix is an unverified diagnosis, not a successful source query. |

## Wake-up rule

Resume only the next-session target above unless a newer authorized queue entry supersedes it. Reconcile the current main SHA, workflow runs, registry and task status first. Do not reopen the exhausted ECB route under its existing identity.