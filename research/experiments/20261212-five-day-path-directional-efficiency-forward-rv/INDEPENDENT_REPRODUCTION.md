# Independent reproduction — path directional efficiency

The primary calculation used a pandas-based daily reindex/rolling pipeline. The independent calculation used a separate standard-library ZIP/gzip/CSV parser, explicit timestamp dictionaries, explicit consecutive-UTC-day window construction, Python aggregation, and NumPy least-squares/bootstrap. It did not import or call the primary analysis pipeline.

## Independent checks

- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de` — exact match.
- Raw catalogue: 1,180.
- Exact eligible active cross-margin perpetuals: 1,167 unique symbols.
- Model-ready symbols: 160.
- Training rows: 105,491.
- OOS rows: 170,196.
- OOS dates: 1,068.
- Baseline QLIKE: 0.6688209415480807.
- Augmented QLIKE: 0.6727592957498373.
- Augmented-minus-baseline: 0.003938354201756575.
- 95% seven-date circular bootstrap interval: [-0.000614081130671342, 0.009476176047630352].
- Median choppiness coefficient: -0.2465921621205882.
- Positive coefficient share: 0.18125.

The primary pandas pipeline and independent stdlib pipeline agree to floating-point precision. The disposition is INCONCLUSIVE because the point estimate is worse but the frozen interval crosses zero.

## Method independence and limitations

The independent parser reconstructs returns only where adjacent retained daily timestamps differ by exactly 86,400 seconds. It constructs prior 1/5/22-session RV, the prior-five-return path-efficiency ratio, and the next-five-return target using explicit timestamp lookups. Both per-symbol OLS specifications are fitted independently; training residual smearing is applied to both; QLIKE is averaged by date after within-date symbol averaging; the deterministic circular block bootstrap is rerun from seed 20261212.

This is an independent calculation path, not an independent data source. Both implementations intentionally use the same frozen archive, sample dates, eligibility predicate, formulas and decision rule. No historical-universe completeness is implied.
