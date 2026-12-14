# Independent reproduction — opening-time history coverage

A separate pandas/NumPy implementation parsed the same pinned ZIP, rebuilt the 1,167 active cross-margin cohort from the raw contract catalogue, joined the coverage table one-to-one by symbol, and computed validated rows as `candle_rows - candle_quarantined_rows`.

## Independent checks

- ZIP SHA-256 matched the frozen value and ZIP CRC passed.
- 1,180 catalogue records; 1,167 exact active cross-margin contracts.
- 870 opening-time-known and 297 opening-time-unknown contracts.
- Four mixed `typeLabel × quoteCoin` strata, 1,139 contracts.
- Group means and medians matched the primary implementation exactly.
- The stratified point estimate matched exactly: −764.364268 validated rows.
- Independent 10,000-draw within-stratum permutation p-value: 0.00009999.
- Independent 10,000-draw stratified bootstrap 95% interval: [−808.9474, −719.3933] rows.

The independent implementation used NumPy's generator and array operations rather than the primary Python-standard-library record/list implementation. Bootstrap endpoints differ slightly because the random-number generator and resampling path differ; both intervals are wholly negative.

## Conclusion

The frozen operational/source-coverage hypothesis is reproduced. The result supports an association between current opening-time metadata presence and observed candle-history length, not a causal or point-in-time listing-age claim. No source or historical-universe acceptance status changes.
