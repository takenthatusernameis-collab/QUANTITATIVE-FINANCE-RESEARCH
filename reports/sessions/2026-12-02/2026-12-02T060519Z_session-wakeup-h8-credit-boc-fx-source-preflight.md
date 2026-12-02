# 2026-12-02 — wake-up: H.8 credit-composition / Bank of Canada FX source candidate

## Research output

The 2026-12-02 daily real-data backtest minimum was already met by the distinct CFTC TFF concentration-breadth experiment, [run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). I did not dispatch another backtest or reuse that target as a new performance claim.

I completed a source and literature screen for a materially different candidate: whether first-release H.8 C&I-loan-share contraction may add predictive information about subsequent broad USD FX volatility. The candidate remains IDEA — NOT ADMITTED. This run authorizes only a bounded source preflight, not a model.

## Source feasibility findings

### H.8 feature

- [ALFRED TOTCI](https://alfred.stlouisfed.org/series?seid=TOTCI) and [ALFRED TOTLL](https://alfred.stlouisfed.org/series?seid=TOTLL) expose weekly Wednesday-ending, seasonally adjusted series in billions of U.S. dollars and release-date metadata beginning 1996-12-06.
- The `TOTLL` title history has intervals beginning 2019-08-09 and 2019-10-25. This is a known metadata break to inspect, not proof that the economic definition or values are continuous.
- The official [H.8 release calendar](https://www.federalreserve.gov/releases/h8/) says releases are generally Friday at 4:15 p.m. Eastern, moved to Thursday at 4:15 p.m. when Friday is a federal holiday.
- The official [H.8 methodology page](https://www.federalreserve.gov/releases/h8/about.htm) says weekly levels are Wednesday close-of-business estimates based primarily on a voluntary panel of about 850 banks/institutions representing around 90% of US commercial-bank assets. It describes proportional historical adjustments for panel shifts/mergers and adjustments for nonbank structural activity.
- This is a plausible first-release source route, but no ALFRED full-history download or official-calendar reconciliation was run yet.

### Bank of Canada target

- The [Bank of Canada background page](https://www.bankofcanada.ca/rates/exchange/background-information-on-foreign-exchange-rates/) documents daily-average rates published by 16:30 ET on Bank head-office business days, a set of roughly two dozen currencies, and methodology/currency-list changes in May 2017, January 2020 and May 2026.
- The rates are indicative daily averages derived from aggregated quotes, not closing prices or executable transaction rates. Same-day observations cannot be used as post-signal targets for a 4:15 p.m. H.8 release because the daily average includes pre-release trading.
- The [Valet API how-to](https://www.bankofcanada.ca/valet-api-how-to/) says no registration or API key is required; the [API documentation](https://www.bankofcanada.ca/valet/docs) exposes series and observation endpoints.
- The documented API does not establish a per-observation first-release or complete historical revision archive. This is the principal target-source risk and must be tested/documented rather than assumed away.

### Literature and novelty

- BIS Working Paper 1161 (15 January 2024), [Global bank lending and exchange rates](https://www.bis.org/publications/working-paper-1161-global-bank-lending-and-exchange-rates), studies cross-currency bank lending flows and their effects on exchange rates.
- IMF WP/26/81 (10 April 2026), [Bank Lending Margins and the Exchange Rate Uncertainty Channel](https://www.imf.org/en/publications/wp/issues/2026/04/11/bank-lending-margins-and-the-exchange-rate-uncertainty-channel-575360), studies the reverse direction: USD FX volatility affects US bank lending and balance sheets.
- The proposed test is therefore predictive and directional, not a new causal claim: does an observable weekly H.8 credit-composition measure add short-horizon information about broad USD FX volatility? Novelty remains provisional pending a deeper review.

## Repository reconciliation

- Main before this handoff: `a7db8ebeb0f92ea7f80fa89c204beb274e78d371`.
- Latest admission guard [#46816557418](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46816557418) passed 429 deterministic tests with 10 optional skips.
- The preceding guard [#46816443062](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46816443062) failed because the dispatch-contract test still expected the retired OFR/ECB command. Commit [a7db8eb](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/a7db8ebeb0f92ea7f80fa89c204beb274e78d371) corrected the test to assert the command and workflow are absent; the subsequent guard passed.
- No queued or in-progress Actions runs were present at reconciliation.
- PR #15 is the only open PR and remains the draft control-bridge PR. It was not changed in this cycle.
- Branch `agent/jolts-alfred-initial-release-source-probe-20261202` is identical to main (0 ahead, 0 behind, 0 commits). It has no PR or active Actions run. I left it untouched as a possible concurrent reservation rather than racing an unconfirmed owner.
- No source files, workflow, hypothesis implementation or empirical result were created in this cycle.

## Decision and next step

Created a LOW, two-cycle source-only task:

- [Task: H.8 C&I share / Bank of Canada FX source preflight](../../../../tasks/H8-CREDIT-COMPOSITION-BOC-FX-SOURCE-PREFLIGHT.md)
- [Active queue](../../../../tasks/ACTIVE-QUEUE.md)
- [Hypothesis registry](../../../../research/HYPOTHESIS-REGISTRY.md)

Cycle 1 (official source and novelty screen) is complete. Cycle 2 must implement deterministic tests and a fixed exact-SHA workflow, add the exact owner-comment command to the mainline control bridge and PR #15 body, then run one bounded source preflight. The workflow must retain raw files only in a short-retention artifact and persist metadata only.

The target source is not accepted unless the Bank of Canada provides enough historical first-release/revision evidence for point-in-time use. If it does not, close the task INCONCLUSIVE/INFEASIBLE after the two-cycle cap; do not weaken the gate or backtest current-vintage data.

No hypothesis was admitted, no model/backtest was run, no strategy was ranked, and no trading or PnL claim is made.
