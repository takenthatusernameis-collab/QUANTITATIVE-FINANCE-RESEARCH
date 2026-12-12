# Results — high-volume downside pressure → next-observed-session return

**Disposition: TEST_COMPLETED_INCONCLUSIVE (forecast-only; not trading alpha).**

## Sample and integrity

- Pinned source: MEXC GitHub Actions run `48133793141`, artifact `16212166674`.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed; 2,372 members.
- Raw catalogue: 1,180 perpetual records; exact active cross-margin predicate: 1,167 unique symbols.
- Membership retained: 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified; quote denominations USD (10), USD1 (21), USDC (41), USDT (1,095).
- Validated candle files: 619,271 rows; all 1,167 eligible symbols had a candle member. The six separately quarantined malformed source rows were not repaired or interpolated. No additional malformed OHLCV rows were found in the validated CSV members.
- Model-ready: 241 symbols (190 crypto, 49 unclassified, 2 commodity). Equity and FX remain in catalogue membership but did not satisfy the frozen >=100-row pre-2025 training requirement. This is a material breadth limitation, not a universe-membership filter.
- Feature/target rows: 593,961. Training: 187,436 rows / 241 symbols. The 2024-12-31 target date was purged (278 rows). OOS: 170,387 rows / 241 symbols over 707 target dates, 2025-01-01 through 2026-12-08.
- Next-observed-bar elapsed time: median 1 day, 95th percentile 1 day. No missing dates were filled or bridged; target is the next recorded daily candle.

## Primary result

The frozen model asked whether a negative return on an unusually high-turnover day predicts a next-observed-session rebound beyond separate current-return and turnover-surprise main effects.

| Metric | Baseline | Baseline + pressure interaction |
|---|---:|---:|
| Date-first OOS standardized-return MSE | 1.6208640440 | 1.6221119842 |

- Augmented-minus-baseline MSE: **+0.0012479402** (+0.07699% relative deterioration).
- Fitted interaction coefficient: **−0.04125697**, opposite the preregistered positive prediction.
- 95% circular seven-date block-bootstrap interval for date-level augmented-minus-baseline loss: **[−0.00187278, +0.00485666]**; it crosses zero.
- Bootstrap: 5,000 replications, fixed seed `20261212`.

The point estimate worsened and the interaction coefficient has the wrong sign, but the date-block uncertainty interval crosses zero. Under the frozen decision rule the result is **INCONCLUSIVE**, not a positive result and not a definitive rejection of the broader liquidity-pressure mechanism.

## Independent reproduction

A materially separate standard-library `zipfile`/`gzip`/`csv` reader plus NumPy implementation reproduced the sample counts, fixed-effect coefficients, date-first MSEs, loss difference and bootstrap interval. Maximum displayed differences were below `1e-14` for the primary metrics and coefficients. See `independent_reproduce.py` and `INDEPENDENT_AUDIT.md`.

## Limitations

This is a forecast diagnostic using a current-active survivor cohort, not a causal test of liquidity provision. The 1,167-member catalogue is not proven historically exhaustive; historical listing/delisting membership remains unresolved. Only 241 symbols had >=100 valid training rows before 2025, and model-ready coverage contained no equity or FX contracts. The `amount` field was normalized within each symbol and never compared across quote denominations. Funding was not used. No costs, portfolio construction, short feasibility, P&L or trading execution were tested. **No validated/promotable trading alpha is established.** Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Implementation correction disclosure

The first local pass treated zero quote-notional observations as malformed and used an oversimplified category mapping. Before finalizing the result, the parser was corrected to retain non-negative `amount` (zero is valid for this field) and to copy the repository's explicit metadata-label category classifier. The corrected sample retained 619,271 validated rows and reproduced the same primary coefficients/loss metrics; corrected category membership matches the committed 1,167-symbol universe manifest. The independent implementation was separately corrected to center the interaction feature by training symbol means; its final output matches the primary result. These are implementation corrections, not parameter or threshold tuning. The in-session freeze is exploratory rather than confirmatory.
