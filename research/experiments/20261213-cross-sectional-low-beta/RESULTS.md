# Results — MEXC cross-sectional low-beta long/short test

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** Exploratory portfolio backtest; not validated/promotable trading alpha.

## Data integrity
- Run 48133793141; artifact 16212166674.
- ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Catalogue 1,180; exact active cross-margin cohort 1,167.
- All 1,167 candle-member hashes matched coverage.csv; 1,165 symbols had valid candle rows and two had zero rows.
- Cohort retained: crypto 776, equity 162, commodity 22, FX 6, unclassified 201. No category, quote or settlement filter.
- No gap bridging or row repair. Protected 256-panel indices 584–730 not accessed.

## Frozen design
Trailing 60 consecutive daily returns estimate each instrument's beta to the same raw typeLabel × quoteCoin group's equal-weight leave-one-out return. On Monday UTC signals, long the lowest beta quintile and short the highest within each group with at least 20 ready names. Group sleeves equally weighted; gross exposure 1x long + 1x short. Hold next five consecutive daily returns; rebalance next Monday. OOS signals: 2024-01-01 to 2026-11-30.

## Results
153 non-overlapping weekly blocks. One, two or three eligible groups contributed on 76, 28 and 49 blocks. Qualifying groups: unclassified/USDT (153 blocks), unclassified/USDC (77), raw typeLabel 2/USDT (49). This is narrower than the 1,167-member catalogue.

At assumed 8bp fees + 5bp slippage per one-way traded notional:
- Mean net block return +0.6251%; 95% circular five-week bootstrap interval **[−0.4087%, +1.6667%]** (5,000 draws, seed 20261213), crossing zero.
- Compounded total +86.67%; annualized return 23.72%; annualized volatility 47.75%; Sharpe 0.683; max drawdown −42.40%; positive-block frequency 50.33%.
- Gross total +109.59%; gross Sharpe 0.766.
- Low-beta long leg compounded −72.98%; mean block −0.6253%, Sharpe −0.680.
- Short high-beta leg P&L compounded +218.33%; mean block +1.4883%, Sharpe +0.869.

| Slippage | Total net | Annualized | Sharpe | Max DD |
|---:|---:|---:|---:|---:|
| 0bp | +95.17% | 25.62% | 0.715 | −42.32% |
| 2.5bp | +90.87% | 24.66% | 0.699 | −42.36% |
| 5bp | +86.67% | 23.72% | 0.683 | −42.40% |
| 10bp | +78.53% | 21.85% | 0.651 | −42.47% |

## Interpretation
The positive point estimate is not decisive: the predeclared interval crosses zero, the low-beta long leg loses money, the short leg drives most gains, and drawdown is large. Only one to three raw metadata/quote groups qualify on a given date; 153 blocks are not independent. Current-active survivorship remains. Costs are assumptions, not verified account-specific execution costs.

**Decision: INCONCLUSIVE.** Do not tune beta window, quintile width, group definition or holding period. Not a causal result or trading authorization. Source and historical-universe acceptance remain NOT_ESTABLISHED.
