# Independent reproduction — intraday body to next-session body return

**Result: PASS for the frozen numerical specification; TEST_COMPLETED_INCONCLUSIVE remains unchanged.** This reproduction was rebuilt from the raw pinned archive in a separate Python/pandas implementation, not by reading the experiment's precomputed panel or result JSON.

## Source and universe checks

- Downloaded artifact: MEXC run 48133793141 / artifact 16212166674.
- SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de` (exact match).
- ZIP CRC: PASS.
- Raw contract catalogue: 1,180 records.
- Independently reapplied `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol: 1,167 eligible contracts.
- Independently verified all 1,167 candle-member SHA-256 hashes.
- Parsed 619,271 candle rows. No interpolation or gap bridging was used.

## Independent construction

For each eligible symbol, parsed its original compressed candle CSV, required positive finite open/close prices, sorted and deduplicated timestamps, and retained only consecutive UTC daily bars. Constructed:

- prior body: `log(close_t / open_t)`;
- prior close-to-close return: `log(close_t / close_(t-1))`;
- target: next consecutive session's `log(close_(t+1) / open_(t+1))`.

A symbol was model-ready only if it had at least 100 training target observations through 2024-12-31. The 245 ready symbols were all raw `typeLabel == 0`; this remains a narrow model-ready subset, not a universe claim.

The baseline was a common-slope OLS with per-symbol fixed intercepts and prior close-to-close return. The augmented model added prior body return. Slopes were estimated by within-symbol demeaning on training observations only; symbol intercepts were reconstructed from training means. OOS predictions used target dates 2025-01-01 through 2026-12-07. The primary metric was the equal-weight mean of each date's cross-sectional MSE.

Uncertainty was independently recalculated with 5,000 circular seven-date moving-block bootstrap draws, seed 20261214.

## Reproduced results

| Quantity | Independent result |
|---|---:|
| Eligible MEXC contracts | 1,167 |
| Candle members hash-verified | 1,167 |
| Candle rows parsed | 619,271 |
| Model-ready symbols | 245 |
| Training rows | 192,883 |
| OOS rows | 172,970 |
| OOS dates | 706 |
| Baseline date-first MSE | 0.002988147156179358 |
| Augmented date-first MSE | 0.002988146684766318 |
| Augmented-minus-baseline MSE | −4.71413040833813e−10 |
| 95% seven-date block interval | [−1.139841847022689e−9, +1.929546278543848e−10] |
| Baseline slope on lagged close-to-close return | −0.019201480503306795 |
| Augmented slope on lagged close-to-close return | −7.379927010972775 |
| Augmented slope on lagged body return | +7.360724491530378 |

The point improvement is negligible and the interval crosses zero. The result remains **TEST_COMPLETED_INCONCLUSIVE**. It is not signed order flow, causal information diffusion, a portfolio result or trading alpha.

## Limitation

This independently reconstructs the intraday-body panel, readiness set, fixed-effect regressions, date-first OOS MSEs and bootstrap from the raw pinned archive. It does not resolve the separate typeLabel 2 sleeve discrepancy in the idiosyncratic-volatility portfolio audit. Issue #126 remains open, and the offline research-state validator has not been run in this environment.
