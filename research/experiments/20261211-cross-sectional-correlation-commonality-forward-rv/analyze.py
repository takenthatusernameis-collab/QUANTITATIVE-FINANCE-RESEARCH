#!/usr/bin/env python3
"""Reproduce the frozen MEXC cross-sectional commonality forecast test offline."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, math, pathlib, sys
import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve()
RESEARCH = HERE.parents[2]
sys.path.insert(0, str(RESEARCH))
from build_mexc_cross_margin_universe import build_universe

RUN_ID = "48133793141"
ARTIFACT_ID = 16212166674
ARTIFACT_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
SEED = 20261211

def contiguous(values):
    return all(int(values[i]) - int(values[i-1]) == 86400 for i in range(1, len(values)))

def fit_model(train, test, add_corr):
    cmean = float(train['corr'].mean())
    cstd = float(train['corr'].std(ddof=0)) or 1.0
    def matrix(frame):
        x = np.column_stack([
            np.ones(len(frame)),
            np.log(frame.rv1.to_numpy()),
            np.log(frame.rv7.to_numpy()),
            np.log(frame.rv28.to_numpy()),
        ])
        if add_corr:
            x = np.column_stack([x, (frame['corr'].to_numpy() - cmean) / cstd])
        return x
    x = matrix(train)
    y = np.log(train.target.to_numpy())
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    smear = float(np.mean(np.exp(y - x @ beta)))
    pred = np.exp(matrix(test) @ beta) * smear
    actual = test.target.to_numpy()
    ratio = pred / actual
    loss = ratio - np.log(ratio) - 1
    return beta, smear, pred, loss

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-zip", type=pathlib.Path, required=True)
    ap.add_argument("--output-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(args.artifact_zip.read_bytes()).hexdigest()
    if digest != ARTIFACT_SHA256:
        raise SystemExit(f"pinned archive SHA mismatch: {digest}")
    built = build_universe(args.artifact_zip, args.output_dir / "built",
                           expected_run_id=RUN_ID,
                           expected_artifact_sha256=ARTIFACT_SHA256,
                           expected_artifact_id=ARTIFACT_ID)
    universe = pd.read_csv(args.output_dir / "built" / "universe.csv")
    candles = pd.read_csv(args.output_dir / "built" / "candles_panel.csv.gz")
    candles = candles.sort_values(["symbol", "time"])
    g = candles.groupby("symbol", sort=False)
    candles["prev_close"] = g.close.shift(1)
    candles["prev_vol"] = g.vol.shift(1)
    candles["prev_time"] = g.time.shift(1)
    ok = ((candles.time - candles.prev_time) == 86400) & (candles.vol > 0) & (candles.prev_vol > 0)
    candles["ret"] = np.where(ok, candles.close / candles.prev_close - 1, np.nan)
    returns = candles.loc[candles.ret.notna(), ["time", "symbol", "ret"]]
    wide = returns.pivot(index="time", columns="symbol", values="ret").sort_index()
    daily = returns.groupby("time").ret.agg(["mean", "count"]).sort_index()
    dates = [int(x) for x in wide.index]
    market = {int(t): float(r["mean"]) for t, r in daily.iterrows() if int(r["count"]) >= 100}
    market_n = {int(t): int(r["count"]) for t, r in daily.iterrows()}
    rows = []
    for i, t in enumerate(dates):
        if t not in market or i < 27 or i + 5 >= len(dates):
            continue
        hist20 = dates[i-19:i+1]
        past28 = dates[i-27:i+1]
        future5 = dates[i+1:i+6]
        if not contiguous(hist20) or not contiguous(past28) or not contiguous(future5):
            continue
        if any(x not in market for x in past28 + future5):
            continue
        window = wide.loc[hist20]
        window = window.loc[:, window.notna().all(axis=0)]
        x = window.to_numpy(dtype=float)
        if x.shape[1] < 100:
            continue
        sd = x.std(axis=0, ddof=1)
        keep = np.isfinite(sd) & (sd > 1e-12)
        x = x[:, keep]
        n = x.shape[1]
        if n < 100:
            continue
        z = (x - x.mean(axis=0)) / x.std(axis=0, ddof=1)
        avg_corr = (float(np.var(z.sum(axis=1), ddof=1)) - n) / (n * (n-1))
        rv1 = market[t] ** 2
        rv7 = sum(market[d] ** 2 for d in past28[-7:])
        rv28 = sum(market[d] ** 2 for d in past28)
        target = sum(market[d] ** 2 for d in future5)
        if min(rv1, rv7, rv28, target) <= 0:
            continue
        rows.append({"date": t, "corr": avg_corr, "n_corr": n,
                     "market_n": market_n[t], "rv1": rv1, "rv7": rv7,
                     "rv28": rv28, "target": target})
    frame = pd.DataFrame(rows)
    frame["date_text"] = frame.date.map(lambda x: dt.datetime.fromtimestamp(int(x), dt.timezone.utc).strftime("%Y-%m-%d"))
    train = frame[frame.date_text <= "2023-12-26"].copy()
    test = frame[(frame.date_text >= "2024-01-01") & (frame.date_text <= "2026-12-03")].copy()
    if len(train) < 100 or len(test) < 100:
        raise SystemExit("insufficient frozen train/OOS rows")
    b0, s0, p0, l0 = fit_model(train, test, False)
    b1, s1, p1, l1 = fit_model(train, test, True)
    delta = l1 - l0
    rng = np.random.default_rng(SEED)
    boots = np.empty(5000)
    n = len(delta)
    for b in range(len(boots)):
        starts = rng.integers(0, n, size=math.ceil(n/7))
        idx = np.concatenate([(np.arange(st, st+7) % n) for st in starts])[:n]
        boots[b] = delta[idx].mean()
    ci = np.quantile(boots, [0.025, 0.975])
    decision = "TEST_COMPLETED_REJECT" if (ci[0] > 0 or b1[-1] < 0) else ("TEST_COMPLETED_ADVANCE" if ci[1] < 0 and b1[-1] > 0 else "TEST_COMPLETED_INCONCLUSIVE")
    out = {
        "experiment_id": "20261211-cross-sectional-correlation-commonality-forward-rv",
        "input_sha256": digest, "builder_manifest": built,
        "training_rows": len(train), "training_start": train.date_text.iloc[0],
        "training_end": train.date_text.iloc[-1], "oos_rows": len(test),
        "oos_start": test.date_text.iloc[0], "oos_end": test.date_text.iloc[-1],
        "median_corr_symbols": float(frame.n_corr.median()),
        "min_corr_symbols": int(frame.n_corr.min()), "max_corr_symbols": int(frame.n_corr.max()),
        "baseline_beta": b0.tolist(), "augmented_beta": b1.tolist(),
        "training_corr_coefficient": float(b1[-1]),
        "baseline_smearing": s0, "augmented_smearing": s1,
        "baseline_qlike": float(l0.mean()), "augmented_qlike": float(l1.mean()),
        "augmented_minus_baseline_qlike": float(delta.mean()),
        "relative_change_pct": float((l1.mean()/l0.mean()-1)*100),
        "ci95_augmented_minus_baseline": ci.tolist(),
        "bootstrap_reps": 5000, "block_days": 7, "seed": SEED,
        "decision": decision, "claim_class": "forecast_only_not_trading_alpha",
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
    }
    (args.output_dir / "results.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    frame["split"] = np.where(frame.date_text <= "2023-12-26", "train",
                       np.where(frame.date_text.between("2024-01-01", "2026-12-03"), "oos", "purged_or_outside"))
    frame.to_csv(args.output_dir / "design.csv", index=False)
    test = test.copy()
    test["baseline_qlike"] = l0
    test["augmented_qlike"] = l1
    test["delta_augmented_minus_baseline"] = delta
    test.to_csv(args.output_dir / "daily_oos.csv", index=False)
    print(json.dumps({k: out[k] for k in ("training_rows","oos_rows","baseline_qlike","augmented_qlike","augmented_minus_baseline_qlike","ci95_augmented_minus_baseline","training_corr_coefficient","decision")}, indent=2))

if __name__ == "__main__":
    main()
