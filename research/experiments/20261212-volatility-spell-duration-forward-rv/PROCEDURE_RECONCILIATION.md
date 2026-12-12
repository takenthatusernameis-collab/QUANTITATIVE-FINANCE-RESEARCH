# Procedure chronology — volatility-spell duration experiment

The initial freeze commit `8d685e68e9b01e21e44961401fb8f1aad4a8cc85` recorded the candidate, mechanism, exact 126-observation lagged threshold, state-age definition, target, training/OOS dates, sample minimums, HAR-RV baseline, QLIKE metric, bootstrap and disposition rule before the first OOS calculation.

During the same session, a concurrent owner-authored amendment was committed as `c62a23ad5bda94e8eaf28a67e70212db860a7f05`. It supplied implementation-level conventions: linear quantile interpolation, 1e-14 log floors, explicit OLS rank/singular-value logging, rank-deficient-fit treatment, forecast clipping, finite/positive smearing and forecast checks, and exact bootstrap generator details. The amendment did not alter the hypothesis, source, membership, sample dates, common-row rule, regression terms or advance/reject criterion.

Because the amendment arrived after the first calculation, this is not represented as a fully pre-outcome lock of those additional numerical audit details. Instead, the primary runner was updated to implement them, the complete fit and diagnostics were rerun, and the independent standard-library/NumPy implementation was independently rerun. The model-ready sample, primary QLIKE values, difference, bootstrap interval, coefficient summary and disposition remained unchanged. All 149 baseline fits are full rank 4/4; all 149 augmented fits are full rank 5/5; no rank-deficient symbols exist.

This chronology preserves the original exploratory classification and transparently distinguishes the original freeze from the later implementation-audit addendum.
