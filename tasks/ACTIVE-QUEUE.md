# Active Queue

Last updated: 2026-12-04T18:26:40Z

## Active

The MEXC source-feasibility task is CLOSED — INCONCLUSIVE / NOT ACCEPTED after two cycles. The owner-authorized runner route verified initial API connectivity and representative schema; historical completeness, point-in-time membership and execution-cost gates remain unresolved. No active research item is currently admitted.

## Most recent closed candidate — reference only

**[MEXC perpetual funding-crowding strategy research](MEXC-PERP-FUNDING-CROWDING-RESEARCH.md)**

This is a closure record, not a next-session assignment. Both cycles are consumed; do not resume this candidate or dispatch its retired route. There is no active task. A future investigation requires a materially distinct candidate identity, novelty review and a new timebox.

- Status: CLOSED — INCONCLUSIVE / SOURCE NOT ACCEPTED; CYCLES 1 AND 2 CONSUMED; candidate remains IDEA / NOT ADMITTED.
- Objective: start research of one falsifiable cross-sectional strategy candidate that can be tested on the complete MEXC-listed perpetual universe.
- Cycle 1 outcome: official endpoint contracts, literature and API fee schedule reviewed; actual MEXC GETs could not be executed from this environment. A 2026-12-04 review confirmed the current official REST base is `https://api.mexc.com` (base-domain change dated 2026-01-19); exact endpoint opens still fail before HTTP response here. This is an execution-route blocker, not an HTTP source rejection. Cycle 2 should test this materially distinct host through a fixed-target, owner-authorized exact-SHA runner route. See [route correction](../reports/sessions/2026-12-04/2026-12-04T090900Z_session-mexc-rest-host-route-correction.md).
- Cycle 2 runner result: the fixed-target `.github/workflows/mexc-perp-source-preflight.yml` was dispatched once through PR #15. All three public GET requests returned HTTP 200; the full catalogue contained 696 enabled perpetuals, the sample funding endpoint reported 4,009 records (five returned, four-hour cycle), and seven days of hourly candles returned 168 bars. The raw-response artifact and metadata are retained; see [preflight manifest](../reports/generated/mexc-perp-source-preflight/47396166947/preflight.json). This verifies basic access/schema only, not source acceptance.
- The original workflow's preflight job succeeded and uploaded the artifact, but its separate persistence job initially failed due to the downloaded artifact's nested directory. The path correction was committed as `98f0af5`; the admission/regression suite then passed. The one-shot workflow was not rerun. Raw artifact ID `15872504712`, ZIP SHA-256 `202b32129732140c3f8b14aa8fdb6a6808bd1f4715717be6711c00bd38d1578e`; all three body hashes were independently recomputed and matched the runner manifest.
- Closure hygiene: the MEXC bridge command and manually dispatchable workflow have now been retired. The parser, tests, manifest and raw artifact remain for audit. Any future exchange requires a new task identity and its own fixed-target workflow/command.
- Primary candidate: a contract-specific funding-rate shock, tested for incremental next-funding-interval return information beyond recent momentum and volatility.
- Timebox: LOW; started 2026-12-04T04:51:14Z; deadline 2026-12-06T04:51:14Z; maximum two substantive cycles total. Do not spend the remaining cycle on unchanged retries.
- Disposition: CLOSED INCONCLUSIVE after Cycle 2. A new task identity/timebox is required before investigating historical coverage/vintages, point-in-time membership or cost feasibility; do not repeat the successful base-route probe.
- No model implementation, performance backtest, live trading, private API calls, credentials, or MEXC account configuration is authorized by this handoff.

## Closed-task checkpoint

- Started 2026-12-04T04:51:14Z; original hard deadline 2026-12-06T04:51:14Z; both permitted cycles consumed; closed 2026-12-04T18:17:49Z.
- Cycle 1 direct API opens against `api.mexc.com` failed before HTTP response. Cycle 2 runner run `47396166947` resolved the local environment route issue: catalogue, funding-history and hourly-kline endpoints each returned HTTP 200 and passed the bounded API/schema checks. See the persisted run manifest.
- PR #15 remains open/draft. The exact owner command and fixed runner workflow are now installed. The one authorized dispatch was successful; no private/account API, credentials, proxy, VPN, IP rotation or order endpoint was used.
- Latest located API fees: 0.06% maker / 0.08% taker from 2026-06-01 08:00 UTC, excluding Innovation Zone pairs. Four fills for a two-leg open/close imply fee-only 0.24% maker or 0.32% taker per leg notional, before spread, impact and funding.
- Literature overlap is substantial; generic funding-rate ranking is not a sufficient novelty claim.
- Daily backtest KPI not met in this run; only active assignment is unadmitted source feasibility, so no backtest is authorized.

## Most recent closure

| Task | Disposition | Evidence |
|---|---|---|
| Fresh hypothesis discovery — ECB BLS country-level credit-standard dispersion | CLOSED — INCONCLUSIVE/INFEASIBLE for the exact source route. Two permitted exact-SHA target runs (#47182460825 and #47183208097) both returned HTTP 400. Source acceptance was not established; candidate remains IDEA — NOT ADMITTED. No model or backtest was run. No third run is permitted under this task. | [Final API/key and vintage diagnosis](../reports/sessions/2026-12-04/2026-12-04T015500Z_session-ecb-bls-rest-key-and-vintage-history-diagnosis.md). The suspected duplicated flow prefix is an unverified diagnosis, not a successful source query. |

## Wake-up rule

There is no active next-session target. Reconcile the current main SHA, workflow runs, registry and task status first. Do not reopen the exhausted ECB or MEXC source-feasibility routes under their existing identities. A materially different follow-on needs a new task identity and timebox.