# Active Queue

Last updated: 2026-12-05T07:42:51Z

## Active

**[RBA real-time daily EER cross-country dispersion source feasibility](RBA-REALTIME-DAILY-EER-CROSS-COUNTRY-DISPERSION-SOURCE.md)**

- Task ID: QFR-2026-12-05-RBA-REALTIME-DAILY-EER-CROSS-COUNTRY-DISPERSION-SOURCE-01.
- Status: ACTIVE — LOW source-only discovery; hypothesis remains IDEA / NOT ADMITTED.
- Started: 2026-12-05T07:42:51Z; hard expiry: 2026-12-07T09:00:00Z; maximum two substantive cycles.
- Research lead: RBA RDP 2025-09 supplementary daily NEER/REER panel, with monthly point-in-time vintages for daily observations.
- Candidate question: whether cross-country dispersion in real-time daily REER momentum/volatility contains incremental information about next-month cross-country dispersion of realized NEER/REER returns beyond lagged dispersion and global FX volatility.
- Direct literature overlap is substantial: the RBA paper already evaluates EER forecasts using daily real-time data. This task is strictly source feasibility and novelty assessment; no preregistration, model or backtest.
- Next action: retrieve and hash the exact official supplementary ZIP, inspect the nested Daily_EERs.zip, enumerate every ISO-3 country CSV and vintage, and audit temporal semantics and target construction. See the [official RBA readme](https://www.rba.gov.au/publications/rdp/2025/2025-09/read-me.html).
- No runner/workflow/bridge command is currently authorized or needed; if public artifact access is blocked, establish the exact failure before proposing any fixed-target owner-authorized runner.

## Recently closed — reference only

### MEXC perpetual funding-crowding source feasibility

Closed INCONCLUSIVE / NOT ACCEPTED after two substantive cycles. The fixed-target owner-authorized runner returned HTTP 200 for the contract catalogue, representative funding history and hourly candles (run #47396166947); 696 enabled perpetuals, 4,009 records reported by the sample endpoint (five returned), and 168 hourly bars. This establishes only basic connectivity/schema, not complete history, point-in-time universe membership, survivorship, publication timing or executable costs. The MEXC workflow and bridge command are retired. Do not reopen or repeat the same route. See [manifest](../reports/generated/mexc-perp-source-preflight/47396166947/preflight.json) and [closure task](MEXC-PERP-FUNDING-CROWDING-RESEARCH.md).

### ECB BLS country-level credit-standard dispersion

Closed INCONCLUSIVE/INFEASIBLE for the exact source route after two owner-authorized exact-SHA runs (#47182460825 and #47183208097) returned HTTP 400. Candidate remains IDEA / NOT ADMITTED. Do not perform a third attempt under the same identity. See [final API/key and vintage diagnosis](../reports/sessions/2026-12-04/2026-12-04T015500Z_session-ecb-bls-rest-key-and-vintage-history-diagnosis.md).

## Wake-up rule

Reconcile current main SHA, workflow runs, registry and task status before acting. Resume only the active RBA source task within its two-cycle cap and expiry. Do not restart closed MEXC or ECB work. If the RBA artifact cannot be retrieved or fails temporal/coverage/usage gates, close INCONCLUSIVE/INFEASIBLE with evidence; do not substitute a different source under the same task identity.