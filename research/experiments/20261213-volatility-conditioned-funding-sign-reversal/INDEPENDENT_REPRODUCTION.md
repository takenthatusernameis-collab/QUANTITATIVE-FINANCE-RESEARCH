# Independent reproduction

The primary pipeline used pandas rolling time-window quantiles, aligned complete daily candle closes to funding event timestamps, then fit scikit-learn L2 logistic regression. The independent check used a separate NumPy/SciPy design-matrix construction and direct L-BFGS minimization of the penalized logistic likelihood, rather than the primary estimator/preprocessing pipeline.

It independently reconstructed the 18 training-supported metadata groups, the 54,921 OOS event sample and 252 OOS dates. Its paired date-first Brier improvement was +0.00000355, with a circular seven-date bootstrap 95% interval [−0.00002174,+0.00003040]. The primary implementation's corresponding estimate was −0.00001331, interval [−0.00004038,+0.00001441]. The point estimates differ slightly due to solver/preprocessing implementation; both are economically negligible, both intervals cross zero, and both support the same INCONCLUSIVE disposition.

Independent OOS metrics: Brier 0.23475265 baseline / 0.23473657 augmented; log loss 0.66401542 / 0.66397571; ROC AUC 0.68568482 / 0.68529788.

The reproduction does not claim independent re-acquisition or independent verification of the MEXC source. It uses the same SHA-verified pinned artifact and frozen event panel. The separate solver verifies model/metric sensitivity, while the event-generation implementation remains the canonical replay path. The related absolute-magnitude reversion feasibility preview is disclosed in the preregistration.