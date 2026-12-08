# Candidate discovery decision — MEXC-only research factory

**Task:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-08`  
**Completed:** 2026-12-08T10:40:23Z  
**Disposition:** admit one bounded, offline daily MAX-effect replication  
**Research status:** candidate only; no strategy outcomes calculated

## 1. Starting-state reconciliation

- Canonical branch: `main`; HEAD at discovery start: `94d1cad3e865e48aa1db5d6fd380faf24ef28693`.
- Root README and the institutional long/short research policy were reviewed.
- The earlier 256-contract pair, reversal, 50-day momentum, institutional 6–1/BAB, CLV, volatility-compression, breadth, cross-sectional-dispersion, downside-shock and Amihud studies were reviewed for duplication.
- The 256-contract panel is a **current-catalogue survivor cohort**, not an accepted historical MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.
- The recovery artifact `16097339015` was downloaded once for audit only; its SHA-256 matched `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`, and ZIP integrity passed (2,376 unique members). The five compact evidence files already present on `main` were independently hashed against their artifact SHA-256 values; all five matched. No MEXC requests were made. The raw time-series ZIP remains a bounded-retention Actions artifact; compact evidence is committed.
- The recovered coverage contains 1,184 unique perpetual rows, 1,182 complete candle sources and 1,184 reconciled funding sources. The two candle failures are `ANTHROPIC_USDT` and `SNDKSTOCK_USDT`; funding completed for both. Funding availability timestamps are not supplied. Historical listing/delisting coverage remains incomplete.

## 2. Candidate shortlist

### Candidate A — daily MAX / lottery-demand cross-section

**Question:** Does the maximum daily close-to-close return over the prior 30 completed days predict subsequent returns across the fixed 256-contract MEXC USDT-perpetual cohort?

**Mechanism:** lottery-like demand may cause assets with recent extreme positive daily returns to be bid up, or in crypto the extreme-return exposure may instead proxy for speculative attention and continuation. The sign is therefore empirical but preregistered from the closest daily crypto study: high-MAX assets are expected to outperform low-MAX assets.

**Evidence and distinction:**
- Bali, Cakici and Whitelaw (2011) document a negative MAX-return relation in equities: [NBER working paper / published-version details](https://www.nber.org/papers/w14804).
- Ozdamar, Akdeniz and Sensoy (2021) report a positive relation between prior-month maximum daily return and expected cryptocurrency returns: [Financial Innovation, open access](https://doi.org/10.1186/s40854-021-00291-9).
- A 2025 crypto study finds a negative relation at an hourly/intraday horizon, highlighting frequency dependence rather than establishing the daily MEXC-perpetual result: [Intraday lottery demands in cryptocurrency market](https://doi.org/10.1108/SEF-07-2024-0461).

**Feasibility:** PASS for a narrowly scoped historical replication. The pinned panel has 256 fixed-cohort instruments and 731 common daily bars (2024-12-07 through 2026-12-07), with open/high/low/close needed to compute the signal and next-open price proxy. Existing data are sufficient for a 30-day formation window and weekly holding intervals. Realized funding can be included only as post-settlement P&L attribution, never as a predictive feature. The final 147 bars are excluded; the next 146 bars are hypothesis-specific exploratory validation because the underlying dataset has prior repository exposure.

**Value added:** tests a lottery-demand/extreme-return mechanism, distinct from momentum, reversal, trend, BAB, volatility compression, CLV and Amihud. It has a directly relevant daily-frequency crypto paper and can be evaluated without new data or unverified funding availability.

**Decision:** ADMIT one fixed daily MAX replication. This is a replication, not a novelty claim.

### Candidate B — cross-sectional funding carry

**Question:** Does a long-low-funding / short-high-funding portfolio earn a positive net carry premium?

**Feasibility:** NOT READY as a predictive signal. The pinned funding panel has 679,301 observations across the 256-symbol cohort, with common settlement history from 2025-06-16 16:00 UTC through 2026-12-07 16:00 UTC and reconciled event counts. However, the source provides `settleTime`, not publication/availability time. A one-day lag is a conservative modelling convention but is not evidence that each rate was actually available at the assumed decision time. The README prohibits funding as a predictive feature until availability is established. Funding can still be attributed as a realized cash flow on positions selected by an independently available price signal.

**Decision:** DO NOT ADMIT a funding-ranked strategy on this dataset. Re-entry requires primary evidence of funding-rate publication/availability timing, or a separately justified design that uses funding only as realized P&L rather than as a signal.

### Candidate C — perpetual basis dislocation / basis-risk predictor

**Question:** Does the perpetual premium/discount predict future returns or volatility?

**Feasibility:** FAIL for the pinned data. The panel contains daily contract OHLC and funding settlement events, but no synchronized spot index, mark/index premium or basis observations. A close-to-close price proxy cannot identify the perp-spot basis.

**Decision:** DO NOT ADMIT. Re-entry requires a verified, time-aligned MEXC-native basis or index/mark history with point-in-time availability and adequate coverage; no alternate venue substitution is permitted.

## 3. Selected next experiment

The sole admitted candidate is **MEXC Daily MAX Cross-Sectional Long/Short Replication**.

Frozen at task admission:
- Signal: maximum of the prior 30 completed daily simple close-to-close returns, including the signal day.
- Expected direction: long the highest-MAX quintile, short the lowest-MAX quintile, based on the daily crypto literature; do not reverse the sign after seeing results.
- Cohort: all 256 pinned symbols; 51 per leg with deterministic symbol-order ties.
- Weighting: equal weight within each leg; 1.0x long + 1.0x short, 2.0x gross, initially dollar-neutral.
- Schedule: weekly; signal at close (t), enter/rebalance at next daily open (t+1), exit at open (t+8).
- Development: first 438 common bars. Exploratory validation: next 146 bars. Exclude the final 147 bars entirely from outcome calculations.
- Costs: 8 bp fee per traded notional side; slippage sensitivities 0, 2.5, 5 and 10 bp per side; charge entry, rebalance and terminal close turnover.
- Funding: realized settlement cash flows only while positions are open; positive funding debits longs/credits shorts. No funding signal.
- Baselines: equal-weight cohort, passive cohort HODL, high-MAX long-only and low-MAX short-only.
- No parameter sweep, alternative lookback, alternate holding period, subgroup search or inverse-sign rescue.

The task file freezes the exact calculation and acceptance plan. The next agent must record its exact UTC implementation start, cycle cap and hard deadlines in the task before calculating any strategy outcomes. Difficulty is MEDIUM: maximum four substantive cycles or five calendar days, whichever expires first.

## 4. Decision and limitations

The candidate is admitted because its source fields and fixed-cohort sample are already available and the mechanism is materially distinct. It is not yet a strategy result. Any result must remain limited to the 256-contract current-catalogue survivor cohort. It cannot establish complete historical MEXC universe performance, executable capacity, historical spreads/depth, liquidation behaviour or verified funding publication timing.

No new MEXC request, workflow, dispatch bridge, future-data capture, paper trading, live trading, capital deployment, credential change or external automation modification was made or authorized in this discovery cycle.
