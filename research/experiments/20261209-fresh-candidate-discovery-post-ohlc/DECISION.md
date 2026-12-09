# Fresh candidate-discovery decision — 2026-12-09 post-OHLC

**Task:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-OHLC`  
**Starting main HEAD:** `d29b2dbd88519859c12b46ef517e58ded054e6b6`  
**Exact UTC start:** 2026-12-09T12:18:00Z  
**Difficulty:** LOW; maximum 2 substantive cycles or 2 calendar days, whichever expires first  
**Hard discovery deadline:** 2026-12-11T12:18:00Z  
**Disposition:** admit one bounded price-to-funding forecast diagnostic; no candidate outcomes calculated  
**Research status:** candidate only; not a strategy and not validated

## 1. Reconciliation and protected evidence

The current README, post-OHLC discovery task, Garman–Klass results, institutional long/short policy, peer-volatility results, earlier candidate-discovery decisions, and representative completed pair, momentum, reversal, MAX, same-weekday, low-volatility, Amihud and volatility-compression evidence were reconciled.

The fixed Garman–Klass study remains closed INCONCLUSIVE / NOT ADVANCED. Its augmented QLIKE and log-RMSE were worse, its pooled OOS R² was deeply negative, and its forecast tail was numerically unstable. No alternate range estimator, window, clipping or rescue variant is proposed.

The only eligible data are the pinned offline MEXC current-catalogue survivor panel:
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
- Common daily candle calendar: 731 bars, 2024-12-07 through 2026-12-07 UTC.
- Funding history in the pinned cohort begins 2025-06-16T16:00:00Z and contains 679,301 observations in the previously audited panel.

The 256 instruments are current-catalogue survivors, not a complete point-in-time historical MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`. The final candle indices 584–730 are prohibited. No new MEXC or alternate-venue requests were made. No strategy outcomes or candidate-specific statistics were calculated in this discovery.

## 2. Comparative shortlist

### A — Price-pressure forecasting of subsequent realized funding cash flows

**Question:** Does a contract's trailing seven-day signed price return predict the signed sum of its MEXC funding payments over the following seven days?

**Mechanism:** Persistent directional price pressure may coincide with one-sided leveraged demand in perpetual contracts. If long demand is stronger, the perpetual may trade at a premium and the subsequent funding cash flow may be more positive; negative price pressure may correspond to the opposite direction. This is a testable association, not proof of trader positioning or causal price pressure.

**Frozen candidate direction:** higher trailing seven-day signed return predicts a higher subsequent seven-day cumulative signed funding rate. The signal uses price candles only. Funding observations are the future dependent variable and are never used as a predictor.

**Why materially distinct:** Prior momentum, reversal, MAX and low-volatility tasks use subsequent price returns as their principal outcome. Prior carry research considered funding-ranked portfolios, which is not admissible as a predictive feature while publication availability is unknown. This candidate instead asks whether an independently observable price-only signal forecasts a later realized funding cash-flow outcome. It is not a return-premium strategy, a funding-sorted portfolio or a volatility forecast.

**Pinned-data feasibility:** CONDITIONAL PASS. The pinned panel contains daily OHLC for the fixed 256-symbol cohort and 679,301 reconciled funding events with settlement timestamps. The target can be measured from funding events strictly after the signal cutoff. Before any outcome calculation, the successor must verify from the exact pinned raw funding schema that the per-event rate is the rate applied at settlement, confirm its units and interval semantics, and reconcile event coverage by symbol and forecast window. If these conditions fail, stop without substituting a proxy. The common funding history begins 2025-06-16T16:00:00Z, so usable development origins begin no earlier than the first complete forward funding window after that date.

**Closest literature and distinction:**
- Kim (2026), *Perpetual futures as predictors of Bitcoin volatility*, Journal of Empirical Finance 89, DOI 10.1016/j.jempfin.2026.101779, studies funding/realized-volatility features as predictors of Bitcoin spot volatility. It reverses the predictor/target direction and uses high-frequency Bitcoin data; it does not test daily price pressure predicting subsequent MEXC settlement cash flows. https://doi.org/10.1016/j.jempfin.2026.101779
- Liu (2026), *What Funding Does to Crypto Factor Returns: Evidence from Perpetual Futures*, SSRN posted 1 December 2026, decomposes perpetual factor returns into price and funding components and documents concentrated funding drag. It motivates measuring funding as an outcome/cash-flow component, but does not establish this price-pressure-to-future-funding forecast. https://ssrn.com/abstract=7736138
- He, Wang and Zhang (2026), *A Shared Template Without Shared Feedback: Funding Rates in Cryptocurrency Perpetual Futures*, SSRN, develops and tests a funding-feedback mechanism using Binance data. It emphasizes that nominal funding rules do not guarantee identical feedback; it does not test this MEXC daily lagged-price predictor. https://ssrn.com/abstract=6185958
- Cao, Zhai and Luo (2024), *Anatomy of Cryptocurrency Perpetual Futures Returns*, Journal of Futures Markets, reviews price-volume and basis drivers of perpetual returns. It is adjacent perpetual-market pricing research, not a direct replication of the proposed dependent variable. https://www.research.ed.ac.uk/en/publications/anatomy-of-cryptocurrency-perpetual-futures-returns/

**Limitations:** Only about 18 months of common funding history are available, leaving a short chronological validation segment and low effective time-series sample size despite 256 cross-sectional observations. The panel is survivor-biased; funding publication time is not documented; settlement is the event time, not proof of real-time availability. The result can support only exploratory predictive association in this fixed cohort, not a deployable forecast or tradable strategy.

**Decision:** ADMIT one bounded offline predictive diagnostic, subject to the successor's raw-schema and event-coverage gate. No trading portfolio or capital allocation is proposed.

### B — Own-volatility forecasting of future absolute funding burden

**Question:** Does trailing realized volatility forecast the next week's absolute cumulative funding burden?

**Why not selected:** The target differs from previous volatility forecasts, but the proposed predictor is too close to the already completed low-volatility premium, peer-volatility, volatility-compression and OHLC range-information studies. It would reuse a heavily explored volatility feature family and create avoidable researcher degrees of freedom. Re-entry would require a distinct mechanism or a pre-existing literature specification that is not merely a different target attached to the same volatility signal.

### C — Lagged funding persistence predicting future funding

**Question:** Does past settled funding predict future funding persistence or sign changes?

**Why not selected:** The funding panel has settlement event timestamps but no verified publication/availability timestamps. Using past funding as a predictive feature would violate the README's information-timing restriction. A one-event or one-day lag is not proof of availability. Re-entry requires primary MEXC evidence of funding-rate publication timing or a documented availability timestamp.

## 3. Decision

| Rank | Candidate | Distinctness | Pinned-data feasibility | Decision |
|---:|---|---|---|---|
| 1 | Price pressure → subsequent signed funding cash flows | High: different dependent variable and no funding predictor | Conditional pass; raw schema/window completeness must be checked before outcomes | Admit one diagnostic |
| 2 | Own volatility → future absolute funding burden | Moderate; predictor overlaps several completed studies | Technically plausible | Do not admit |
| 3 | Funding persistence → future funding | Distinct target dynamics, but predictor timing unsupported | Fails information-availability gate | Do not admit |

The institutional long/short preference is not applicable as a mandate. This is a forecast diagnostic, not a portfolio-return strategy. Do not invent a short leg or calculate strategy P&L.

## 4. Handoff

Prepared one successor: [MEXC price-pressure to future funding forecast](../../tasks/MEXC-PRICE-PRESSURE-FUTURE-FUNDING-FORECAST-2026-12-09.md), tracked in GitHub issue #69.

The successor must record its exact UTC start and MEDIUM timebox before outcome calculation; verify all pinned hashes using the canonical shared loader; validate funding-rate units/interval semantics and complete future event windows; use only price-derived predictors; fit only on development data; and use exploratory validation origins 438–576 with all target events ending by the index-583 boundary. It must never read indices 584–730. If the funding schema or window completeness fails, close INCONCLUSIVE/INFEASIBLE without a substitute target.

No MEXC requests, alternate-venue data, workflows, future capture, paper/mock trading, live orders, capital deployment, credentials or external automation changes occurred.
