# Preregistration — MEXC OHLC range-information variance forecast

**Task ID:** `MEXC-OHLC-RANGE-VARIANCE-FORECAST-2026-12-09`  
**Status:** CLOSED — INCONCLUSIVE / NOT ADVANCED  
**Difficulty:** LOW; maximum two substantive cycles or two calendar days.  
**Start:** 2026-12-09T10:16:40Z. **Hard expiry:** 2026-12-11T10:16:40Z.

Frozen question: does a trailing seven-day mean Garman–Klass daily OHLC variance proxy add predictive information for the next seven completed daily squared close-to-close returns beyond own-history variance features, across the fixed 256-contract MEXC USDT-perpetual current-catalogue survivor cohort?

Baseline predictors are prior 7- and 28-day means of squared daily simple returns ending at t. Augmented model adds trailing 7-bar mean GK through t. Target is the next seven completed daily squared returns, strictly after t. Fit pooled OLS with asset fixed effects on `log(target+1e-12)`; standardize predictors using development-only population mean/std; exponentiate forecasts. No funding feature.

Development origins 28–430 (targets end by 437); exploratory validation 438–576 (targets end by 583). Indices 584–730 prohibited. Primary metric paired mean QLIKE difference (baseline minus augmented); secondary log-RMSE and pooled OOS R² versus development-mean target. Bootstrap: circular 7-date blocks, 5,000 replicates, seed 20261209.

Advance required positive QLIKE improvement with 95% interval strictly above zero, non-worse log-RMSE, positive pooled OOS R², concentration caps, and no data/chronology failures.

Frozen definitions/config hash recorded before model fitting: `bf1501512695a6675dfed2447c9ad0e5849bea1acc032ca0642da477d8dd859f`. Implementation hash was not captured before first outcome calculation; final implementation SHA-256 is `3ff35f5b007c5c9cbc19d0a8999d94505fd261dcd25bd700c5e4e683f7965c5f`. This is a procedural deviation, not pre-outcome code freezing.
