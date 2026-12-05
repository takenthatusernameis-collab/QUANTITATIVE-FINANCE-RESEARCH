# Active Queue

Last updated: 2026-12-05T19:30:33Z

## Active

**Assignment:** [SPF dispersion → Treasury curve volatility source preflight](SPF-DISPERSION-TREASURY-CURVE-VOL-SOURCE-PREFLIGHT.md)  
**Candidate:** `CAND-2026-12-05-SPF-DISPERSION-TREASURY-CURVE-VOL`  
**Type:** pre-admission feature/target source feasibility and novelty screen — **not an admitted hypothesis**  
**Started:** 2026-12-05T19:24:04Z  
**Deadline:** 2026-12-07T19:24:04Z  
**Budget:** LOW; maximum two substantive cycles  
**State:** 1/2 substantive cycles used. Cycle 1 returned INCONCLUSIVE before HTTP for the official Excel workbooks; the feature source is NOT ACCEPTED and the target has not been tested. No preregistration or backtest exists.  
**Next action:** Cycle 2 may only test a materially different, already-authorized source-acquisition route or official representation. The main-branch dispatch listener has no SPF-specific command. Do not edit PR #15 or self-authorize a runner. If no approved route exists, close this candidate INCONCLUSIVE/INFEASIBLE by the deadline, park it with its re-entry condition and advance/replenish the pipeline.

No admitted hypothesis/backtest task is currently active. This assignment exists to screen an unadmitted candidate and does not authorize model implementation, target inspection for selection, or trading.

## Candidate pipeline

[research/CANDIDATE-PIPELINE.md](../research/CANDIDATE-PIPELINE.md) is the durable inventory for all unadmitted ideas. Current health: one candidate is in screening but blocked on source-file retrieval, three are parked for explicit reasons and one is closed. There are no ready reserves; this is below the preferred reserve depth; replenish with at least three materially distinct candidate concepts where evidence supports them. Parked/closed candidates do not count as ready reserves. A failed candidate must not reset or close this pipeline.

## Recently closed — reference only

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
