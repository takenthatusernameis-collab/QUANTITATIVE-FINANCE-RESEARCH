# MEXC Perpetual Funding-Crowding Strategy — Source Feasibility and Candidate Research

**Status:** CLOSED — INCONCLUSIVE / SOURCE NOT ACCEPTED; CYCLES 1 AND 2 CONSUMED; CLOSED 2026-12-04T18:17:49Z  
**Candidate ID:** QFR-2026-12-04-MEXC-PERP-FUNDING-CROWDING-SHOCK-01  
**Owner:** Current research session  
**Admission:** IDEA — NOT ADMITTED. This is discovery and source-feasibility work, not a preregistration.

## Objective

Begin research on one falsifiable strategy-model idea that can be tested across the current MEXC-listed perpetual-contract universe. The immediate objective is to determine whether the candidate has an economically defensible mechanism, genuinely usable public data, and a realistic route to a point-in-time, cost-aware test.

## Candidate mechanism to challenge

**Funding-crowding shock and subsequent relative-return reversal.**

Question: does an unusually positive funding rate for a contract, relative to that contract's own recent settled-funding history, predict weaker asset-specific returns over its next funding interval after accounting for recent price momentum and volatility?

The economic intuition is that persistently positive funding means longs pay shorts; an unusually positive rate may signal crowded leveraged long demand and vulnerability to underperformance or reversal, while unusually negative funding may indicate crowded shorts. This is a hypothesis, not an assumed fact. The next session must challenge it against relevant research, alternative explanations and the actual timing/meaning of MEXC's published fields before fixing a directional preregistration.

Candidate construction to investigate:

- Use the most recent *settled* funding rate, not a predicted or still-changing rate. Standardize it against a trailing, contract-specific history using a robust statistic; require an explicitly justified minimum history.
- Rank the complete eligible cross-section within economically comparable settlement-currency groups. The candidate portfolio is dollar-neutral: long the lower funding-shock tail and short the higher funding-shock tail, with simple equal notional as the initial baseline.
- Align the forward target to the next complete funding interval using the instrument's actual collection/settlement cycle. Do not assume every contract settles on a fixed eight-hour schedule.
- Measure forward price return and the funding cash flow separately, then net the applicable fees and defensible slippage assumptions.
- Compare against a same-universe price-only momentum baseline and a simple recent-volatility baseline. The key question is incremental information, not whether raw funding ranks happen to correlate with returns.

Do not select thresholds, holding periods or direction after inspecting the final test sample. Record plausible alternatives and multiplicity before admission.

## Universe policy

1. Retrieve the full contract catalogue from the official MEXC Futures contract-info endpoint. Record the exact UTC snapshot time and preserve the raw response/hash.
2. Inventory every returned instrument and its futureType, quoteCoin, settleCoin, state, type, createTime, openingTime, fee fields and other relevant metadata. The documentation identifies futureType=1 as perpetual and state=0 as enabled; validate the live response rather than assuming it.
3. Keep the primary research universe as broad as the data and economic comparability permit. Group by settlement/quote currency where necessary; do not silently mix incompatible instruments or silently drop non-USDT groups. Do not narrow by preferred asset names, popularity tags or backtest outcomes.
4. Any exclusion must be based on a recorded status, contract mismatch, objective data-quality failure, or a preregistered liquidity/execution rule. Report counts and reasons from the full inventory.

## Official public data routes to verify

Use read-only public GET requests only. MEXC's integration guide says public endpoints do not require authorization or signatures. Do not create an API key, call private/account endpoints, place orders, alter permissions or configure an account.

- Contract catalogue: GET /api/v1/contract/detail/country — instrument identity, perpetual/settlement fields, current state, listing timestamps and published fee/risk metadata.
- OHLCV: GET /api/v1/contract/kline/{symbol} — align price returns with funding settlements. The published maximum is 2,000 candles per request; verify pagination and completeness.
- Funding history: GET /api/v1/contract/funding_rate/history — paginate by symbol; preserve fundingRate, settleTime and collectCycle. The documented maximum page size is 1,000.
- Ticker: GET /api/v1/contract/ticker — current best bid/ask, turnover and open interest; useful for present-day inventory and liquidity diagnostics, not historical liquidity by itself.
- Optional microstructure checks: GET /api/v1/contract/depth/{symbol} and GET /api/v1/contract/deals/{symbol}. The recent-trades endpoint is not a substitute for a complete historical trade tape.

Official documentation:
- [Futures API integration guide](https://www.mexc.io/api-docs/futures/integration-guide)
- [Contract information](https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-info)
- [Candlestick data](https://www.mexc.io/api-docs/futures/market-endpoints/get-candlestick-data)
- [Funding-rate history](https://www.mexc.io/api-docs/futures/market-endpoints/get-funding-rate-history)
- [Funding rate](https://www.mexc.io/api-docs/futures/market-endpoints/get-funding-rate)
- [Ticker](https://www.mexc.io/api-docs/futures/market-endpoints/get-ticker-contract-market-data)
- [Order-book depth](https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-order-book-depth)
- [Recent trades](https://www.mexc.io/api-docs/futures/market-endpoints/get-recent-trades)

The docs establish the intended endpoint contract, not that the endpoints work from this repository's Actions runner or that all required historical observations exist. Test the actual source routes on the runner if needed; do not use a generic network probe as a substitute. Retain status codes, response bodies, content types, timestamps, request parameters, pagination counts and hashes. Respect documented rate limits and retry only transient errors.

## Mandatory feasibility gates

**A. Real endpoint acceptance.** Verify the contract list and representative price/funding data through the actual environment intended for the research. A successful response for one instrument is not acceptance for the full universe.

**B. Universe and history coverage.** Quantify contract count, active status, first/last timestamps, missing intervals and funding-history pagination. Test that price and funding timestamps can be joined without look-ahead. Do not infer publication time from settleTime; determine when a settled rate becomes observable and apply a conservative delay/buffer.

**C. Point-in-time membership and survivorship.** The current contract catalogue alone does not establish which instruments were listed or delisted at each historical date. Test whether historical listing/delisting membership can be reconstructed from authoritative data. If it cannot, either label any historical result explicitly as a current-survivor-universe study with material bias, or choose a prospective snapshot-and-observation design. Never present it as an unbiased historical universe backtest.

**D. Trading-friction credibility.** Verify the correct applicable API fee schedule rather than assuming displayed web/app fees equal API fees; compare contract metadata fee fields with the official API fee rules. Current ticker/depth/trade snapshots do not establish historical spreads or market impact. If historical execution data is unavailable, state that limitation, use transparent conservative cost sensitivity, and do not claim historically executable net PnL.

**E. Novelty and falsifiability.** Check the registry and relevant literature for funding carry, funding-rate momentum, crowded-positioning reversal and momentum-conditioned funding signals. Keep one primary hypothesis and a small set of explicit baselines; do not turn a parameter sweep into multiple discoveries.

**F. Reproducibility.** Pin the exact source, code and response provenance. Distinguish request/runtime failure from source rejection, and distinguish source acceptance from hypothesis admission.

## Bounded execution plan

The timebox started at 2026-12-04T04:51:14Z and expires at 2026-12-06T04:51:14Z (UTC). Maximum two substantive cycles; Cycle 1 is consumed.

- **Difficulty:** LOW, source feasibility and candidate research only.
- **Budget:** maximum 2 substantive cycles and 2 calendar days; the earlier limit governs.
- **Cycle 1:** reconcile current main and active runs; capture and validate the full contract catalogue; test representative public OHLCV and funding-history routes; establish the actual schema, response timing, page coverage and initial history/survivorship risks; perform a focused literature/registry novelty check.
- **Cycle 2:** only if a material issue remains and a distinct route or meaningful coverage expansion exists, resolve it. If gates pass, freeze a preregistration with the directional hypothesis, universe, signal timing, target, baselines, costs, splits, acceptance/falsification criteria and timebox *before* performance-result inspection. If gates fail or remain uncertain, close with the strongest supported INCONCLUSIVE/INFEASIBLE disposition and next materially different source route.
- Do not spend a cycle on an unchanged retry. No third attempt under this task identity.

## 2026-12-04 Cycle 1 checkpoint — official contract/literature screen; live execution blocked

- Starting main: 39a12e6c9bb62ee5c37233adf88b1275004fe71d. Latest 30 Actions runs contained no queued/in-progress runs; latest was successful admission guard #47255053881 on commit 30180c2. PR #15 remains open/draft.
- Contract-info docs define futureType=1 as perpetual and state=0 as enabled; expose quote/settlement coins, create/open timestamps and contract metadata. This is schema documentation, not a live inventory. https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-info
- Funding-history docs require symbol, page_num and page_size (maximum 1,000); return fundingRate, settleTime and collectCycle. Example BTC_USDT response reports 1,619 records. Retention and when settled values become observable are unspecified. https://www.mexc.io/api-docs/futures/market-endpoints/get-funding-rate-history
- OHLCV maximum is 2,000 candles/request; larger spans require segmented windows. Ticker contains current bid/ask, 24-hour turnover and open interest, not historical execution quality. https://www.mexc.io/api-docs/futures/market-endpoints/get-candlestick-data ; https://www.mexc.io/api-docs/futures/market-endpoints/get-ticker-contract-market-data
- Latest located API fee schedule: 0.06% maker / 0.08% taker effective 2026-06-01 08:00 UTC, excluding Innovation Zone pairs. Four executions across two-leg open/close imply fee-only 0.24% maker or 0.32% taker per leg notional, before spread/impact/funding. https://www.mexc.co/announcements/api-updates/futures-19
- Literature overlap: peer-reviewed crypto-futures research covers basis/momentum; perpetual-futures predictor work covers basis, momentum, liquidity, size and volatility; 2026 work directly studies funding-rate dynamics and cross-venue integration. Generic funding-rate ranking is not a novel contribution without a sharper incremental question. https://onlinelibrary.wiley.com/doi/10.1002/fut.22425 ; https://www.research.ed.ac.uk/en/publications/anatomy-of-cryptocurrency-perpetual-futures-returns/ ; https://www.mdpi.com/2227-7390/14/2/346
- Direct API opens through the available web interface returned internal access errors before HTTP response. This is not an MEXC HTTP status and not source rejection. No raw response, inventory, funding row or candle was obtained.
- PR #15 allowlist has no MEXC command; no MEXC-specific runner workflow or direct workflow-dispatch capability was identified. No authorization bypass attempted.
- Cycle 1 consumed. Cycle 2 only for a materially different, owner-authorized exact-SHA runner route. If unavailable before deadline, close INCONCLUSIVE/INFEASIBLE for execution/access, not source rejection or performance NO-GO. No model/backtest/preregistration/performance inspection.

## Completion criteria

A successful discovery session produces either:

1. An admitted, frozen and reproducible research specification with actual source acceptance, defensible point-in-time universe handling and a transparent cost plan; **or**
2. A concise, evidence-backed closure that identifies exactly which source/data/market-friction gate failed and what materially different route could resolve it.

A source preflight, parser test, documentation change or workflow run is not a strategy backtest. No performance backtest is allowed until admission and preregistration are complete. No live trading, capital deployment, or external automation changes are authorized.

## Handoff discipline

Update the single active queue, registry and one session report only when the state changes. Keep this task file as the sole detailed scope. Do not create another skill, dashboard, general-purpose probe or broad automation framework for this assignment. Continue independent, already-admitted research only if the queue and scientific gates authorize it.


## 2026-12-04 follow-up — corrected official Futures REST access host; Cycle 2 not yet consumed

A fresh review of the current official MEXC Futures integration guide resolved an important ambiguity in the previous endpoint handoff:

- The current Futures API integration guide explicitly specifies the REST access URL as `https://api.mexc.com` and states that public endpoints do not require authorization or signatures: https://www.mexc.io/api-docs/futures/integration-guide
- The official Futures API change log records that the Futures API base domain changed to `https://api.mexc.com` on 2026-01-19: https://www.mexc.io/api-docs/futures/update-log
- Current endpoint paths remain `/api/v1/contract/detail/country` and `/api/v1/contract/funding_rate/history`; the current contract-info and funding-history pages specify the response fields and limits: https://www.mexc.io/api-docs/futures/market-endpoints/get-contract-info and https://www.mexc.io/api-docs/futures/market-endpoints/get-funding-rate-history
- Direct opens of the two exact `api.mexc.com` public endpoints through this web interface still failed before an HTTP response. This is not an endpoint HTTP rejection and does not establish runner reachability.

This is a materially different route to test, not a cosmetic retry: any prior probe using the legacy `contract.mexc.com` REST host would not establish availability of the currently documented `api.mexc.com` host. Cycle 2 remains available and should use an owner-authorized, fixed-target, exact-SHA GitHub Actions runner to call the current host directly, capture HTTP status/content type/body hashes and validate the full catalogue plus representative funding-history and OHLCV responses. Do not treat this documentation correction as source acceptance. No model, backtest or preregistration is authorized. Do not call private endpoints, create credentials, or place orders.


## 2026-12-04 Cycle 2 runner-fallback implementation and execution — completed

The missing owner-authorized runner path is being added as a fixed, one-shot public-data preflight:

- Exact PR #15 comment: `/qfr-preflight-mexc-perp-market-data-source`.
- Fixed target: `.github/workflows/mexc-perp-source-preflight.yml`.
- Fixed host: `https://api.mexc.com`; fixed GET routes: contract catalogue, one representative enabled perpetual's funding-history page 1, and seven days of hourly candles.
- The target validates control-PR actor/comment/branch provenance, requires `source_sha == GITHUB_SHA`, checks out that exact commit, runs deterministic parser/schema tests and records UTC timing, HTTP status, content type, response size/hash, retry count, schema checks and contract-universe shape.
- Raw response bodies remain in a 30-day Actions artifact. Only the compact manifest may be written to `reports/generated/`, and only if `main` still equals the exact dispatched source SHA.
- The probe is limited to unauthenticated public-market-data GETs. It does not create credentials, call private/account endpoints, place orders, accept a source, admit a hypothesis or run a backtest.
- Local pre-HTTP network failures may use this alternate execution environment. HTTP 401/403/451, geographic/legal/account restrictions or terms-based denials must stop the route; no proxy, VPN, IP rotation, alternate identity or private-endpoint fallback is allowed. A persistent 429 is also terminal after bounded Retry-After-aware retries.
- This was the single remaining Cycle 2 route; it was dispatched once and must not be repeated under this task identity. The raw-response artifact has been inspected. No third attempt is authorized.


## 2026-12-04 Cycle 2 execution result and disposition

**Runner:** GitHub Actions run [47396166947](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47396166947), dispatched through the exact owner-authenticated PR #15 command against source commit `f9119243274e87681818ce0f2077a154ffbb9d32`. The bridge succeeded. The preflight job, exact-SHA checkout, deterministic tests, and three HTTP requests succeeded. The raw-response artifact (ID `15872504712`) was uploaded with 30-day retention. Its ZIP SHA-256 is `202b32129732140c3f8b14aa8fdb6a6808bd1f4715717be6711c00bd38d1578e`; the four archive members were inspected, and the three raw-response hashes match the manifest exactly.

**Verified public API result:**

- Contract catalogue: HTTP 200, JSON, full-list shape confirmed, 696 rows; all 696 were enabled perpetual contracts (`futureType=1`, `state=0`). Settlement/quote group counts were USDT/USDT 632, USDC/USDC 37, USD1/USD1 17, and ten additional USD-quoted non-stable settlement combinations.
- Representative contract: `0G_USDT`, active perpetual, API enabled, sample taker fee field 0.0002 and maker field 0. The sample does not imply uniform fees across the universe.
- Funding history: HTTP 200, API/schema check passed, first page returned five rows from 4,009 total available observations for this contract; its reported collection cycle was four hours.
- Hourly candles: HTTP 200, API/schema check passed, 168 `Min60` observations over the requested seven-day window.
- All requests were unauthenticated public GETs. No credentials, account/private endpoints, orders, proxies, VPNs or IP-rotation methods were used.

**Persistence repair:** the workflow preflight job completed successfully and uploaded the artifact, but the separate metadata-persistence job failed because `actions/download-artifact` preserved the artifact's `mexc-perp-preflight/` directory while the copy step expected the manifest at the download root. The download root was corrected to `$RUNNER_TEMP` in commit `98f0af5`; the repository admission/regression suite passed afterward. The original one-shot workflow was not rerun, so the corrected persistence job was not exercised end-to-end. The manifest was persisted separately in `reports/generated/mexc-perp-source-preflight/47396166947/preflight.json`; the raw artifact's ZIP digest and all three response-body hashes were independently verified.

**Dispatch retirement:** after closing the two-cycle task, the MEXC command was removed from the PR #15 bridge and the one-shot workflow file was deleted. The historical workflow, code, tests, manifest and Actions artifact remain available as audit evidence. Do not re-dispatch this source task.

**Disposition:** the local network restriction was overcome by a legitimate independent runner environment; the current official MEXC host and three representative public routes are reachable. This is only connectivity and bounded schema evidence. It does **not** establish complete historical coverage across the 696 contracts, historical universe membership, first-publication timing, survivorship treatment, data revisions, liquidity or executable trading costs. Therefore `source_acceptance=NOT_ACCEPTED`, the candidate remains `IDEA — NOT ADMITTED`, and no model, backtest or preregistration was run. Both task cycles are consumed; this task closes INCONCLUSIVE. Any deeper history/vintage/cost work must use a materially different task identity and timebox, not another attempt at the same endpoint probe.
