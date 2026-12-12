# Independent feasibility audit

**Disposition: PASS — frozen candidate correctly classified infeasible.**  
This audit is deliberately limited to feasibility; it does not claim independent reproduction of model outcomes.

## Independent calculation path

The primary pass iterated the per-symbol gzip candle and funding files, generated consecutive daily close-to-close predictors, selected realized settlement events in each half-open 24-hour forward window, and applied the preregistered date thresholds.

The independent pass instead:
1. Read the acquisition's committed `coverage.csv` and parsed each symbol's candle first/last UTC bounds to reconstruct the number of predictor-ready contracts on each signal date.
2. Counted the distinct symbol/date funding-outcome records per date from the saved raw-derived pair panel.
3. Reapplied the frozen thresholds: at least 100 pairs and at least 80% of predictor-ready contracts covered.
4. Applied the frozen calendar split without refitting or moving it.

## Reproduced facts

| Item | Independent result |
|---|---:|
| Exact active cross-margin membership | 1,167 |
| First eligible date | 2026-09-07 |
| First eligible date: valid / predictor-ready | 936 / 941 |
| First eligible date coverage | 99.4687% |
| Last eligible date | 2026-12-07 |
| Qualifying dates, all | 92 |
| Qualifying dates through 2025-12-31 (training) | **0** |
| Qualifying dates 2026-01-06 through 2026-12-03 | 88 |

The independent coverage-boundary denominator is conservative about daily candle availability; it does not impute bars across internal gaps. The same zero-training conclusion is also immediate from the first qualifying date being more than eight months after the frozen training cutoff.

## Reproduction code

The compact calculation below can be rerun against the acquisition's extracted `coverage.csv` and `fast_pair_panel.csv`:

```python
import pandas as pd

coverage = pd.read_csv("coverage.csv")
coverage["first"] = pd.to_datetime(coverage.candle_first_utc, utc=True, errors="coerce")
coverage["last"] = pd.to_datetime(coverage.candle_last_utc, utc=True, errors="coerce")

pairs = pd.read_csv("fast_pair_panel.csv")
pairs["date"] = pd.to_datetime(pairs["T"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
valid_by_date = pairs.groupby("date").symbol.nunique()

eligible = []
for date, valid in valid_by_date.items():
    prior_bar_day = pd.Timestamp(date, tz="UTC") - pd.Timedelta(days=1)
    ready = int(((coverage["first"] <= prior_bar_day) &
                 (coverage["last"] >= prior_bar_day)).sum())
    if valid >= 100 and valid / max(ready, 1) >= 0.80:
        eligible.append(date)

assert len(eligible) == 92
assert min(eligible) == "2026-09-07"
assert max(d for d in eligible if d <= "2026-12-03") == "2026-12-03"
assert not any(d <= "2025-12-31" for d in eligible)
assert sum("2026-01-06" <= d <= "2026-12-03" for d in eligible) == 88
```

The pair panel is an intermediate derived file from the pinned archive, not a new market-data source. The date-range denominator uses coverage metadata, not the primary script's in-memory daily-predictor count.
