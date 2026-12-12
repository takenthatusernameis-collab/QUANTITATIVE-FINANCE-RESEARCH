"""Independent NumPy-only calculation core for contract-age experiment."""
import numpy as np

def demean_by_date(frame, columns):
    result = {c: np.empty(len(frame), dtype=float) for c in columns}
    arrays = {c: frame[c].to_numpy(dtype=float) for c in columns}
    for indices in frame.groupby("date", sort=False).indices.values():
        ix = np.asarray(indices)
        for c in columns:
            result[c][ix] = arrays[c][ix] - arrays[c][ix].mean()
    return result

def fit_ols(train, test, features):
    cols = ["y", "age", "x1", "x7", "x28"]
    a, b = demean_by_date(train, cols), demean_by_date(test, cols)
    X = np.column_stack([np.ones(len(train))] + [a[f] for f in features])
    beta = np.linalg.lstsq(X, a["y"], rcond=None)[0]
    Xe = np.column_stack([np.ones(len(test))] + [b[f] for f in features])
    pred = Xe @ beta
    mse = np.mean((b["y"] - pred) ** 2)
    return beta, pred, mse
