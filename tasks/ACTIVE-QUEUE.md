# Active Queue

Last updated: 2026-12-05T11:49:32Z

## Active

None. The RBA daily EER source-only task closed early as INCONCLUSIVE / INFEASIBLE because the official supplementary ZIP could not be retrieved in the available runtime. No other admitted or active task is assigned. Do not restart closed MEXC or ECB work.

## Recently closed — reference only

### RBA real-time daily EER cross-country dispersion source feasibility

Closed 2026-12-05T11:49:32Z as **INCONCLUSIVE / INFEASIBLE — ARTIFACT ACCESS NOT ESTABLISHED IN AVAILABLE RUNTIME**. Official RBA HTML documentation confirms monthly point-in-time daily NEER/REER vintages, ISO-3 country CSV organization and separate actuals, but the exact supplementary ZIP could not be downloaded: local HTTPS failed before HTTP with DNS resolution failure and the web reader returned an internal access error for the ZIP. No HTTP response, archive bytes, checksum, nested ZIP, country coverage, CSV schema, missingness or rights audit was obtained. Cycle 2 was conditional on successful Cycle 1 retrieval and was not authorized. No model, preregistration or backtest occurred. A follow-on requires a new timebox and explicit owner-authored fixed-target runner command through PR #15; do not retry or substitute another source under this identity. See [closure report](../reports/sessions/2026-12-05/2026-12-05T114932Z_session-rba-eer-artifact-access-disposition.md).



### MEXC perpetual funding-crowding source feasibility

Closed INCONCLUSIVE / NOT ACCEPTED after two substantive cycles. The fixed-target owner-authorized runner returned HTTP 200 for the contract catalogue, representative funding history and hourly candles (run #47396166947); 696 enabled perpetuals, 4,009 records reported by the sample endpoint (five returned), and 168 hourly bars. This establishes only basic connectivity/schema, not complete history, point-in-time universe membership, survivorship, publication timing or executable costs. The MEXC workflow and bridge command are retired. Do not reopen or repeat the same route. See [manifest](../reports/generated/mexc-perp-source-preflight/47396166947/preflight.json) and [closure task](MEXC-PERP-FUNDING-CROWDING-RESEARCH.md).

### ECB BLS country-level credit-standard dispersion

Closed INCONCLUSIVE/INFEASIBLE for the exact source route after two owner-authorized exact-SHA runs (#47182460825 and #47183208097) returned HTTP 400. Candidate remains IDEA / NOT ADMITTED. Do not perform a third attempt under the same identity. See [final API/key and vintage diagnosis](../reports/sessions/2026-12-04/2026-12-04T015500Z_session-ecb-bls-rest-key-and-vintage-history-diagnosis.md).

## Wake-up rule

Reconcile the current `main` SHA, Actions runs, registry and latest session report before acting. The `## Active` section above is the only current assignment pointer.

- If it names an unexpired task, resume only within that task's frozen scope, cycle budget, deadlines and authorization.
- If it says `None` (the current state), begin fresh, bounded hypothesis discovery under a new task identity. Do not revive the RBA, MEXC or ECB source routes, or either closed fresh-discovery task. They remain historical evidence, not active assignments.
- Compare at least three materially distinct mechanisms where evidence supports three. For each, identify a falsifiable prediction, credible baseline, plausible feature and target, official source, historical coverage, publication/vintage timing, completeness, access/terms, and related work. Prefer a viable research question, not merely the easiest downloadable dataset.
- Admit at most one candidate only after feature and target source acceptance, novelty/multiplicity review, and a frozen preregistration with a difficulty-adjusted timebox. No backtest before these gates. If none pass, leave the queue empty, record the exact failed gate and strongest next safe action, and continue fresh discovery rather than retrying a closed route.
- Use GitHub Actions only as a bounded alternate execution environment for an authorized public endpoint when local transport fails before HTTP. Dispatch only through an existing exact-SHA workflow and owner-authored allowlisted command. Do not create or alter bridge commands or PR #15 to self-authorize; stop on access-control, regional, legal or terms restrictions.
- Count only a materially distinct, valid real-data hypothesis backtest toward the daily target. Source preflights, infrastructure fixes, guard runs and documentation do not count; record missed days truthfully.

Never change scheduled app automation or external systems without explicit authorization.
