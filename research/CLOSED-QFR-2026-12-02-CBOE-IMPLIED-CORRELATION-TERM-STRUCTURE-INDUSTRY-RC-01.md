# Closed candidate — Cboe implied-correlation term structure / 49-industry realized correlation

**Hypothesis ID:** `QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01`  
**Source task:** `QFR-SOURCE-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE`  
**Final status:** IDEA — NOT ADMITTED  
**Source disposition:** CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 LOW-difficulty substantive cycles  
**Closed:** 2026-12-02T13:21:06Z

## Decision

The proposed one-year-minus-one-month Cboe implied-correlation slope was not admitted as a forecasting hypothesis. The source screen completed, but the Cboe feature failed its frozen live-data quality gate and the required point-in-time, licensing and target-alignment evidence was not established. This is not a predictive-performance rejection.

## Evidence

- Cycle 1 [run #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778): successful retrieval; initial parser counted 4 COR1M and 7 COR1Y invalid rows without date classification.
- Cycle 2 [run #46890353769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46890353769): corrected parser found 4 invalid live COR1M OHLC rows and 7 invalid live COR1Y OHLC rows, zero duplicate live dates, 99.237% date alignment and 1,128 common eligible dates.
- The French target has 49 industry columns and 1,138/1,138 post-launch dates with at least 45 valid industries, but it is current-vintage; the latest date in the retrieved snapshot was 2026-09-30.
- The final machine-readable evidence is [preflight.json](../reports/generated/cboe-implied-correlation-term-structure-source-preflight/46890353769/preflight.json).

## Unresolved hard gates

- The public Cboe CSV does not provide an archive-wide first-publication timestamp or historical revision ledger. The licensed DataShop EOD product's next-trading-day delivery description is not proof of the public CDN archive's timing.
- Cboe DataShop identifies its feed as proprietary and prohibits external redistribution. The academic discount is limited to qualifying institutions and academic purposes; no applicable standard research-use license was established.
- The French Data Library reconstructs historical returns monthly and says CRSP revisions can change them. The current archive is not an immutable point-in-time target.
- The Cboe index uses a dynamically selected top-50 SPX basket, whereas the French 49-industry portfolios cover a broader equity universe. This can only be a cross-universe predictor, not a matched-basket correlation-premium study.

## Restrictions

Do not retry the same public-CDN/French-current-vintage route or admit a model under this ID. The exact PR #15 dispatch command and `.github/workflows/cboe-implied-correlation-source-preflight.yml` were retired after the two-cycle cap. The parser, tests and manifests remain for audit. Any materially different source or target requires a new candidate ID, novelty review, source acceptance and a fresh difficulty-adjusted timebox.

No model, backtest, holdout inspection, PnL, strategy ranking, live trading or capital deployment was performed.
