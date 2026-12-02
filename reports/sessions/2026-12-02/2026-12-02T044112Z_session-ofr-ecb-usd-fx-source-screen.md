# Session wake-up — 2026-12-02T044112Z: OFR collateral-wedge variation / ECB FX source screen

## Operating-contract inspection

The current README and active queue were read before work. The queue was empty after the CFTC Weekly Swaps feature-source screen and Federal Reserve H.10 FX target-source screen had both closed at their two-cycle limits. The README explicitly required a materially different source architecture and task identity before any FX research continuation.

The 2026-12-02 daily real-data backtest minimum was already met by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). No duplicate backtest was launched.

## Candidate discovery and rejection

A CFTC TFF leveraged-money / asset-manager positioning gap predicting stock-bond correlation was screened out before implementation as too adjacent to existing work. Grace Xing Hu, Zhao Jin and Jun Pan's *The Stock-Bond Correlation: A Tale of Two Days in the U.S. Treasury Bond Market* (December 2024 draft) constructs a high-frequency stock-bond correlation measure and relates it to ETF flows, asset-manager net futures positions and weekly primary-dealer positions. It is not a direct CFTC TFF replication, but the proposed positioning-to-correlation route did not offer a sufficiently sharp distinction. Source: https://www.aeaweb.org/conference/2025/program/paper/2kn8KbeN

A different candidate was selected: **instability in U.S. tri-party repo collateral pricing as an early signal for broad USD FX volatility**. The feature source is the already pinned OFR preliminary agency/GSE-minus-Treasury collateral-rate wedge, but the signal changes from its level to the five-observation RMS of first differences. The target changes from SOFR percentile dispersion to a broad, equal-weight cross-currency FX volatility proxy derived from ECB reference rates. This is not a re-opening of the closed CFTC/H.10 candidate.

Scoped literature supports the general funding-liquidity / market-liquidity channel and the global dollar-funding / FX transmission mechanism:
- Brunnermeier and Pedersen (2009), *Market Liquidity and Funding Liquidity*: https://www.jstor.org/stable/27647379
- Ivashina, Scharfstein and Stein (2015), *Dollar Funding and the Lending Behavior of Global Banks*: https://www.nber.org/papers/w20828
- Bianchi, Bigio and Engel (2021), *Scrambling for Dollars: International Liquidity, Banks and Exchange Rates*: https://www.nber.org/papers/w29457
- Baba and Packer (2009), *From Turmoil to Crisis: Dislocations in the FX Swap Market*: https://www.bis.org/publications/working-paper-285-turmoil-crisis-dislocations-fx-swap-market-and-after-failure-lehman-brothers

No exact match for the proposed five-observation OFR collateral-wedge variation → broad ECB USD-cross FX realized-variance relation was identified in the scoped search. This is not a claim of exhaustive novelty.

## Candidate specification (not yet preregistered)

- **Feature:** `wedge_t = agency/GSE repo rate_t - Treasury repo rate_t`. Candidate instability signal: RMS of the latest five first differences in `wedge`, in percentage points. Retain the current wedge level as a control.
- **Target panel:** all ECB-published currencies except USD. Convert EUR-base reference rates into USD-per-currency crosses using (USD/CCY = (USD/EUR)/(CCY/EUR)); the EUR cross uses the published USD-per-EUR rate.
- **Daily target:** median squared log return across all available currency crosses for each consecutive ECB fixing interval, requiring at least 20 currencies. No forward-fill, interpolation or zero-return substitution.
- **Candidate forecast:** next five complete fixing-to-fixing intervals, compared with an FX HAR-RV(1,5,22) baseline plus current wedge level. The augmented specification adds wedge variation. This is a forecasting hypothesis, not a trading strategy.

## Point-in-time alignment policy

The OFR source preflight pins the preliminary repo series and uses availability at 15:00 ET on the second subsequent SOFR business/effective-date index. The ECB states that reference rates are normally published around 16:00 CET after a daily concertation around 14:10 CET, so the fixing for the availability date is known before 15:00 ET.

The baseline must use the latest ECB fixing on or before feature availability. The first fixing after availability is used only as the start of the first fully future fixing interval; the return ending at that first future fixing is skipped because it spans pre-signal time. The five target observations are the next five complete fixing-to-fixing returns. This avoids counting a partially pre-signal interval as a future holding/return period.

The ECB page also says reference rates are for information purposes and are not intended for transaction use. The target is therefore a forecast proxy, not an executable price or trading P&L. Source: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html

## Source-only task and implementation

Created the LOW-difficulty, two-cycle / two-day task:
- [Task](../../../tasks/OFR-COLLATERAL-WEDGE-ECB-USD-FX-SOURCE-PREFLIGHT.md)
- [Active queue](../../../tasks/ACTIVE-QUEUE.md)
- [Hypothesis registry](../../../research/HYPOTHESIS-REGISTRY.md)

Implemented the bounded preflight:
- Current ECB EXR all-currency CSV request using SDMX key `D..EUR.SP00.A`.
- Full `includeHistory=true` SDMX GenericData request, parsing version validity intervals and actions.
- `updatedAfter` delta probe, explicitly not treated as a full vintage archive.
- Recent first-validity timestamp comparison against the public around-16:00 Central European release window.
- Currency breadth, no-duplicate, positive-rate, no-forward-fill and minimum aligned-window checks.
- Exact-SHA checkout, authorized control-PR command, cross-comment source-SHA idempotency, short-retention source artifact, and metadata-only manifest persistence with a fast-forward check.

New files:
- `research/ofr_ecb_fx_source_preflight.py`
- `research/test_ofr_ecb_fx_source_preflight.py`
- `.github/workflows/ofr-ecb-usd-fx-source-preflight.yml`
- `tasks/OFR-COLLATERAL-WEDGE-ECB-USD-FX-SOURCE-PREFLIGHT.md`

Updated control bridge and deterministic dispatch-contract tests. The new command is `/qfr-preflight-ofr-ecb-usd-fx-source`. The source screen must be executed before any model or backtest. If full history is too large or the XML schema differs, the second cycle must use a materially different official route or year-chunked retrieval; do not retry an unchanged non-transient failure.

## Boundaries and next step

No model was fitted, no backtest was run, no strategy performance was inspected, no paid data was acquired, no raw market data were committed, and no live orders or capital deployment occurred. The existing OFR feature source remains PROVISIONAL because its complete historical first-publication archive is not established.

Next: commit the task and source-preflight implementation, run the admission guard, then invoke the exact source-preflight command through the authorized control PR bridge. Inspect the current ECB snapshot and includeHistory response before deciding whether the target source is ACCEPTED, PROVISIONAL_ACCEPTED or NOT_ACCEPTED. Only after that decision should a separate MEDIUM hypothesis preregistration be created.

**Effort allocation:** approximately 55% research discovery/source design and 45% repository engineering. No daily KPI credit was claimed for this source-only work.
