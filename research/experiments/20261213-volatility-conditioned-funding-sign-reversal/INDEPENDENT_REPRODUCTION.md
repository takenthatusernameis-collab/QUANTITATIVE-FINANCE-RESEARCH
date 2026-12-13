# Independent reproduction

The primary pipeline used pandas rolling time-window quantiles, aligned complete daily candle closes to funding event timestamps, then fit scikit-learn L2 logistic regression. The independent check used a separate NumPy/SciPy design-matrix construction and direct L-BFGS minimization of the penalized logistic likelihood, rather than the primary estimator/preprocessing pipeline.

The independent implementation reproduced the same 54,921 OOS event observations and 252 dates. Its paired date-first Brier improvement was −0.00000438, with a circular seven-date bootstrap 95% interval [−0.00001326,+0.00000521]. The primary implementation's corresponding estimate was −0.00001691, interval [−0.00002986,−0.00000599]. Both point estimates are negative; the independent interval crosses zero. Both show no improvement from adding high-volatility state.

Independent OOS metrics: Brier 0.21814237 baseline / 0.21814359 augmented; log loss 0.62741375 / 0.62741530; ROC AUC 0.71863677 / 0.71819330.

The reproduction does not claim independent re-acquisition or independent verification of the MEXC source. It uses the same SHA-verified pinned artifact and frozen event panel. The separate solver verifies model/metric sensitivity, while the event-generation implementation remains the canonical replay path. The outcome definition uses strictly opposite nonzero signs; zero funding is not a reversal. The related absolute-magnitude reversion feasibility preview is disclosed in the preregistration.