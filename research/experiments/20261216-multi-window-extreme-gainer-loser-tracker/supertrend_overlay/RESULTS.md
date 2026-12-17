# Supertrend overlay on the multi-window extreme gainer/loser tracker

**Disposition:** TEST_COMPLETED_DESCRIPTIVE  
**Claim class:** event-conditioned indicator overlay; not predictive alpha or an executable strategy.

## Frozen rules

- Daily UTC OHLCV only; ATR(10), Wilder RMA, multiplier 3.0, HL2.
- ATR warm-up requires 10 consecutive valid daily bars; every missing daily bar resets ATR and Supertrend state.
- Initial direction is bearish when ATR first becomes available; initialization does not count as a flip.
- Selected top gainers may enter long only on a fresh bearish-to-bullish flip; selected top losers may enter short only on a fresh bullish-to-bearish flip.
- A flip is known at its daily close; execution is at the next observed daily open. Existing aligned state alone is not an entry.
- Exit at the next observed open after the first opposite confirmed flip, or at the existing event-specific H-interval open if that occurs first.
- Each leg receives 50% of paired notional. An untriggered leg remains cash at zero return. No pyramiding.
- Returns are gross price-only. Fees, slippage, funding, spread, depth and market impact are unavailable and not imputed.

## Full 36-cell overlay

Returns and intervals are percentages. Entry rate is conditional on a valid parent-tracker horizon endpoint.

| Formation | Horizon | Gainer entries | Loser entries | Pair n | ST pair mean | Passive pair mean | Incremental mean | Incremental 95% interval | Holm p |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 389 (18.0%) | 166 (7.7%) | 2,162 | 0.08% | 0.04% | 0.04% | [-0.56%, 0.67%] | 1.0000 |
| 1 | 3 | 476 (22.0%) | 244 (11.3%) | 2,162 | 0.57% | 0.28% | 0.29% | [-0.59%, 1.25%] | 1.0000 |
| 1 | 5 | 512 (23.7%) | 303 (14.0%) | 2,161 | 0.80% | 0.61% | 0.20% | [-1.07%, 1.66%] | 1.0000 |
| 1 | 7 | 539 (25.0%) | 347 (16.1%) | 2,159 | 0.91% | 0.96% | -0.05% | [-1.48%, 1.40%] | 1.0000 |
| 1 | 14 | 613 (28.5%) | 495 (23.0%) | 2,152 | 1.67% | -1.32% | 2.99% | [0.11%, 6.72%] | 1.0000 |
| 1 | 30 | 756 (35.4%) | 777 (36.4%) | 2,136 | 2.57% | -0.44% | 3.02% | [-1.05%, 7.39%] | 1.0000 |
| 3 | 1 | 229 (10.6%) | 110 (5.1%) | 2,160 | 0.09% | 0.53% | -0.44% | [-0.95%, 0.11%] | 1.0000 |
| 3 | 3 | 283 (13.1%) | 186 (8.6%) | 2,160 | 0.60% | 1.71% | -1.11% | [-2.23%, -0.03%] | 1.0000 |
| 3 | 5 | 313 (14.5%) | 244 (11.3%) | 2,159 | 1.06% | 2.50% | -1.43% | [-2.87%, -0.03%] | 1.0000 |
| 3 | 7 | 335 (15.5%) | 298 (13.8%) | 2,157 | 1.19% | 2.42% | -1.23% | [-2.94%, 0.38%] | 1.0000 |
| 3 | 14 | 387 (18.0%) | 411 (19.1%) | 2,150 | 1.48% | 0.74% | 0.74% | [-1.78%, 3.36%] | 1.0000 |
| 3 | 30 | 503 (23.6%) | 647 (30.3%) | 2,134 | 2.12% | -1.32% | 3.44% | [-2.04%, 9.66%] | 1.0000 |
| 5 | 1 | 167 (7.7%) | 90 (4.2%) | 2,158 | 0.14% | 0.85% | -0.71% | [-1.17%, -0.23%] | 0.2520 |
| 5 | 3 | 218 (10.1%) | 147 (6.8%) | 2,158 | 0.33% | 1.60% | -1.26% | [-2.47%, 0.01%] | 1.0000 |
| 5 | 5 | 243 (11.3%) | 187 (8.7%) | 2,157 | 0.81% | 2.33% | -1.53% | [-3.20%, 0.12%] | 1.0000 |
| 5 | 7 | 254 (11.8%) | 222 (10.3%) | 2,155 | 0.81% | 2.38% | -1.56% | [-3.56%, 0.37%] | 1.0000 |
| 5 | 14 | 284 (13.2%) | 321 (14.9%) | 2,148 | 1.02% | 0.87% | 0.15% | [-2.98%, 3.19%] | 1.0000 |
| 5 | 30 | 386 (18.1%) | 530 (24.9%) | 2,132 | 1.84% | 1.47% | 0.37% | [-5.05%, 6.01%] | 1.0000 |
| 7 | 1 | 116 (5.4%) | 64 (3.0%) | 2,156 | 0.19% | 0.74% | -0.55% | [-1.04%, -0.07%] | 0.9176 |
| 7 | 3 | 162 (7.5%) | 119 (5.5%) | 2,156 | 0.50% | 1.41% | -0.91% | [-2.06%, 0.28%] | 1.0000 |
| 7 | 5 | 180 (8.4%) | 143 (6.6%) | 2,155 | 0.90% | 2.25% | -1.36% | [-3.07%, 0.31%] | 1.0000 |
| 7 | 7 | 190 (8.8%) | 169 (7.8%) | 2,153 | 1.08% | 2.21% | -1.13% | [-3.32%, 0.96%] | 1.0000 |
| 7 | 14 | 225 (10.5%) | 270 (12.6%) | 2,146 | 1.21% | 0.82% | 0.39% | [-2.78%, 3.68%] | 1.0000 |
| 7 | 30 | 311 (14.6%) | 456 (21.4%) | 2,130 | 0.97% | 1.58% | -0.61% | [-6.45%, 5.43%] | 1.0000 |
| 14 | 1 | 43 (2.0%) | 32 (1.5%) | 2,149 | 0.05% | -0.06% | 0.11% | [-0.44%, 0.71%] | 1.0000 |
| 14 | 3 | 59 (2.7%) | 60 (2.8%) | 2,149 | 0.03% | 0.23% | -0.19% | [-1.51%, 1.15%] | 1.0000 |
| 14 | 5 | 67 (3.1%) | 89 (4.1%) | 2,148 | 0.01% | 0.68% | -0.67% | [-2.64%, 1.29%] | 1.0000 |
| 14 | 7 | 78 (3.6%) | 117 (5.5%) | 2,146 | 0.15% | 1.16% | -1.01% | [-3.63%, 1.67%] | 1.0000 |
| 14 | 14 | 109 (5.1%) | 191 (8.9%) | 2,139 | 0.18% | 2.43% | -2.24% | [-5.92%, 1.49%] | 1.0000 |
| 14 | 30 | 165 (7.8%) | 357 (16.8%) | 2,123 | -0.41% | 2.10% | -2.50% | [-9.96%, 4.97%] | 1.0000 |
| 30 | 1 | 12 (0.6%) | 20 (0.9%) | 2,133 | 0.04% | 0.33% | -0.30% | [-0.73%, 0.14%] | 1.0000 |
| 30 | 3 | 21 (1.0%) | 52 (2.4%) | 2,133 | 0.13% | 1.03% | -0.90% | [-2.17%, 0.35%] | 1.0000 |
| 30 | 5 | 31 (1.5%) | 81 (3.8%) | 2,132 | 0.30% | 2.38% | -2.07% | [-3.89%, -0.30%] | 0.8192 |
| 30 | 7 | 41 (1.9%) | 102 (4.8%) | 2,130 | 0.28% | 3.51% | -3.23% | [-5.88%, -0.72%] | 0.3036 |
| 30 | 14 | 68 (3.2%) | 154 (7.3%) | 2,123 | -0.47% | 5.81% | -6.27% | [-12.22%, -1.38%] | 0.2992 |
| 30 | 30 | 143 (6.8%) | 315 (15.0%) | 2,107 | -0.84% | 13.14% | -13.98% | [-26.31%, -4.36%] | 0.0720 |

## Interpretation

The paired comparison is Supertrend-managed 50/50 event-pair return minus passive 50/50 gainer-long/loser-short return on the same event dates with valid parent horizon endpoints. No-entry legs remain cash and contribute zero; missing endpoints remain unavailable.
The 36-cell Holm adjustment controls the fixed formation/horizon comparison family. Conditional leg statistics and participation rates must be read alongside pair returns because entry may be delayed or absent.
Events overlap and selected symbols repeat; the ledgers are event-level observations, not a capital-constrained portfolio. No fees, slippage, funding, market impact or executable capacity are established.
The parent tracker's later exploratory period is not an untouched holdout. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Durable compressed ledgers

Six formation-window event ledgers and the 36-cell summary are retained as deterministic gzip CSV files. The raw CSV intermediates were verified and removed after independent raw-archive reproduction.

| File | Rows | Compressed bytes | SHA-256 |
|---|---:|---:|---|
| EVENT_LEDGER_L01.csv.gz | 2,162 | 478,375 | 9d4a96d73aa0cec0cb2924d28859fdda8b355d019f1cfeda130d8d0c9839ef8e |
| EVENT_LEDGER_L03.csv.gz | 2,160 | 418,530 | 2a575c198ae087b1461c0e4078a6bd02e38ca188ed03b8f74281ae79d23e5487 |
| EVENT_LEDGER_L05.csv.gz | 2,158 | 384,646 | 1a80fc6ff562e5ef85626d141ce2efd176c26d18ba7c10194b5184797099cdd8 |
| EVENT_LEDGER_L07.csv.gz | 2,156 | 358,244 | 6112877467c17c75f08eb5874e39ac9fdb9cd8c6fe943df76f714f3d21c29aeb |
| EVENT_LEDGER_L14.csv.gz | 2,149 | 313,846 | 63d8e585d1840c3dc67bedf5dfa09e7ca4afcfe4f22a6eaf7de7f16928e8db7a |
| EVENT_LEDGER_L30.csv.gz | 2,133 | 295,461 | 9a39f1ea67b8a65d085bd22619e401cfc1c0fa5ed29fe1873c75c47624e541fc |
| SUMMARY_36_CELLS.csv.gz | 36 | 6,622 | d80daad43e1be132f722c11e7685de1f8b714984edabec849b9b50a4408ea68d |
