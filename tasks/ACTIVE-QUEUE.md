# Active Queue

Last updated: 2026-12-06T07:40:00Z

## Active

**Assignment:** [BIS LBS currency-claim dispersion → FX realized volatility source preflight](BIS-LBS-CURRENCY-CLAIM-DISPERSION-FX-VOL-SOURCE-PREFLIGHT.md)  
**Candidate:** `CAND-2026-12-05-BIS-LBS-CURRENCY-CLAIM-DISPERSION-FX-VOL`  
**Type:** pre-admission feature/target source feasibility and novelty screen — **not an admitted hypothesis**  
**Started:** 2026-12-06T05:40:00Z  
**Deadline:** 2026-12-08T05:40:00Z  
**Budget:** LOW; maximum two substantive cycles  
**State:** Cycle 1 of 2 completed. Official documentation screen found a material mismatch between reporting-jurisdiction and detailed-currency dimensions; exact SDMX keys and payload remain unverified. ECB daily rates are a provisional target lead only. No source is accepted. No preregistration or backtest exists.  
**Next action:** Use Cycle 2 only to resolve whether an already-authorized official SDMX representation can recover the intended dimensions and exact series keys. Do not silently substitute A6.1's counterparty-country × currency construct; that would require a new candidate identity. If the intended dimensions are absent, close this candidate INCONCLUSIVE/INFEASIBLE and advance the pipeline.

No admitted hypothesis/backtest task is currently active. This assignment exists to screen an unadmitted candidate and does not authorize model implementation, target inspection for selection, or trading.

## Candidate pipeline

[research/CANDIDATE-PIPELINE.md](../research/CANDIDATE-PIPELINE.md) is the durable inventory for all unadmitted ideas. Current health: one candidate is in screening, five are parked/closed for explicit reasons, and two genuine unadmitted RESERVE concepts remain. One reserve was promoted after the SPF route was closed. Both reserves remain untested and are not ready for admission. Continue comparative discovery without padding the pool; parked/closed candidates do not count as reserves. A failed candidate must not reset or close this pipeline.

## Recently closed — reference only

### SPF dispersion → Treasury curve volatility source feasibility

Closed 2026-12-06T05:40:00Z as **INCONCLUSIVE / INFEASIBLE — OFFICIAL WORKBOOK RETRIEVAL NOT ESTABLISHED**. Cycle 1 local retrieval failed before HTTP. Cycle 2 tested the distinct official per-variable workbook representation linked from the Philadelphia Fed TBOND data page; the web reader returned an internal access error for the XLSX URL. No HTTP status, bytes, checksum, workbook schema, target coverage or terms were established. No SPF-specific exact-SHA command exists on `main`; no runner was self-authorized. The candidate is parked, not performance-rejected. Do not retry either workbook route under this identity. See `reports/sessions/2026-12-06/2026-12-06T054000Z_session-spf-source-route-closure.md`.



### RBA real-time daily EER cross-country dispersion source feasibility

Closed 2026-12-05T11:49:32Z as **INCONCLUSIVE / INFEASIBLE — ARTIFACT ACCESS NOT ESTABLISHED IN AVAILABLE RUNTIME**. Official RBA HTML documentation confirms monthly point-in-time daily NEER/REER vintages, ISO-3 country CSV organization and separate actuals, but the exact supplementary ZIP could not be downloaded: local HTTPS failed before HTTP with DNS resolution failure and the web reader returned an internal access error for the ZIP. No HTTP response, archive bytes, checksum, nested ZIP, country coverage, CSV schema, missingness or rights audit was obtained. Cycle 2 was conditional on successful Cycle 1 retrieval and was not authorized. No model, preregistration or backtest occurred. Do not retry or substitute another source under this identity. See [closure report](../reports/sessions/2026-12-05/2026-12-05T114932Z_session-rba-eer-artifact-access-disposition.md).

### MEXC perpetual funding-crowding source feasibility

Closed INCONCLUSIVE / NOT ACCEPTED after two substantive cycles. The fixed-target owner-authorized runner returned HTTP 200 for the contract catalogue, representative funding history and hourly candles (run #47396166947); 696 enabled perpetuals, 4,009 records reported by the sample endpoint (five returned), and 168 hourly bars. This establishes only basic connectivity/schema, not complete history, point-in-time universe membership, survivorship, publication timing or executable costs. The MEXC workflow and bridge command are retired. Do not reopen or repeat the same route. See [manifest](../reports/generated/mexc-perp-source-preflight/47396166947/preflight.json) and [closure task](MEXC-PERP-FUNDING-CROWDING-RESEARCH.md).

### ECB BLS country-level credit-standard dispersion

Closed INCONCLUSIVE/INFEASIBLE for the exact source route after two owner-authorized exact-SHA runs (#47182460825 and #47183208097) returned HTTP 400. Candidate remains IDEA / NOT ADMITTED. Do not perform a third attempt under the same identity. See [final API/key and vintage diagnosis](../reports/sessions/2026-12-04/2026-12-04T015500Z_session-ecb-bls-rest-key-and-vintage-history-diagnosis.md).

## Wake-up rule

Reconcile current `main`, exact HEAD, active and recent Actions runs, open PRs/issues, this queue, the candidate pipeline, registry and latest session report before acting. The `## Active` section is the only current assignment pointer; the candidate pipeline is a persistent inventory, not a second assignment.

- If an assignment is active, resume only within its frozen scope, cycle budget, deadlines and authorization. Verify its referenced task and artifacts against current `main`.
- When the active assignment closes or expires, advance the next eligible `SCREEN NEXT` candidate in the pipeline. Begin fresh discovery only when no eligible candidate remains. Never restart from a blank shortlist merely because one candidate failed.
- Keep one source/target preflight active at a time, but retain multiple independent candidates in the pipeline. Aim for one `SCREEN NEXT` and at least two genuine `RESERVE` candidates where evidence supports them. If fewer qualify, say why and replenish through comparative discovery; never pad the pool.
- For each candidate, identify its falsifiable mechanism, credible baseline, feature/target, official source, full history, publication/vintage timing, completeness, access/terms, novelty family, blocker and next action. Select for research value and evidence quality, not download convenience.
- On candidate failure, classify the evidence, update only that candidate's state and re-entry condition, and advance the next candidate. A candidate timebox does not timebox or close the parent pipeline. Never retry a closed route without a materially different source/evidence path and a new identity.
- Admit at most one candidate only after feature and target sources separately pass, novelty/multiplicity review passes, and a complete preregistration is frozen. No model/backtest before these gates.
- Use GitHub Actions only as a bounded alternate execution environment for an authorized public endpoint when local transport fails before HTTP. Dispatch only through an existing exact-SHA workflow and owner-authored allowlisted command. Do not create or alter bridge commands or PR #15 to self-authorize; stop on access-control, regional, legal or terms restrictions.
- Count only a materially distinct, valid real-data hypothesis backtest toward the daily target. Source preflights, infrastructure fixes, guard runs and documentation do not count; record missed days truthfully.

Never change scheduled app automation or external systems without explicit authorization.
