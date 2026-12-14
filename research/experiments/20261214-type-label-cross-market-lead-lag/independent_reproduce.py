#!/usr/bin/env python3
"""Independent raw-archive reproduction for 20261214-type-label-cross-market-lead-lag.

Usage: python independent_reproduce.py /path/to/pinned-mexc-artifact.zip
Requires numpy. No network access.
"""
from __future__ import annotations
import csv, gzip, hashlib, io, json, math, sys, zipfile
from collections import defaultdict
import numpy as np

EXPECTED_ZIP_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
MIN_DAILY_NAMES = 20
SEED = 20261214
DRAWS = 5000
BLOCK = 7

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def main(path: str) -> None:
    raw_zip = open(path, "rb").read()
    assert sha256(raw_zip) == EXPECTED_ZIP_SHA256, "pinned ZIP SHA-256 mismatch"
    z = zipfile.ZipFile(io.BytesIO(raw_zip))
    assert z.testzip() is None, "ZIP CRC failure"
    manifest = json.loads(z.read("manifest.json"))
    assert manifest["run_id"] == "48133793141"
    assert manifest["perpetual_catalogue_count"] == 1180
    catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
    active = [r for r in catalogue if r.get("futureType") == 1
              and r.get("positionOpenType") in (2, 3) and r.get("state") == 0
              and r.get("apiAllowed") is not False and r.get("symbol")]
    assert len(active) == 1167
    coverage_rows = list(csv.DictReader(io.TextIOWrapper(
        io.BytesIO(z.read("coverage.csv")), encoding="utf-8")))
    coverage = {r["symbol"]: r for r in coverage_rows}
    assert len(coverage) == 1180

    # Verify all 1,167 active-cohort candle and funding members before analysis.
    for meta in active:
        cov = coverage[meta["symbol"]]
        assert sha256(z.read(cov["candle_file"])) == cov["candle_file_sha256"]
        assert sha256(z.read(cov["funding_file"])) == cov["funding_file_sha256"]

    groups = {0: defaultdict(list), 2: defaultdict(list)}
    active_usdt = {0: 0, 2: 0}
    for meta in active:
        label = meta.get("typeLabel")
        if meta.get("quoteCoin") != "USDT" or label not in groups:
            continue
        active_usdt[label] += 1
        sym = meta["symbol"]
        c = coverage[sym]
        cb = z.read(c["candle_file"])
        fb = z.read(c["funding_file"])
        assert sha256(cb) == c["candle_file_sha256"]
        assert sha256(fb) == c["funding_file_sha256"]
        previous = None
        with gzip.GzipFile(fileobj=io.BytesIO(cb)) as gz:
            reader = csv.DictReader(io.TextIOWrapper(gz, encoding="utf-8"))
            for row in reader:
                ts, close = int(row["time"]), float(row["close"])
                if previous is not None:
                    pts, pc = previous
                    if ts - pts == 86400 and close > 0 and pc > 0:
                        value = math.log(close / pc)
                        if math.isfinite(value):
                            groups[label][ts].append(value)
                previous = (ts, close)

    daily = {
        label: {t: float(np.median(v)) for t, v in rows.items()
                if len(v) >= MIN_DAILY_NAMES}
        for label, rows in groups.items()
    }
    common = sorted(set(daily[0]) & set(daily[2]))
    rows = [(t, daily[0][t], daily[2][t], daily[2][t+86400], daily[0][t+86400])
            for t in common if t+86400 in daily[0] and t+86400 in daily[2]]
    data = np.asarray(rows, dtype=float)
    assert data.shape == (403, 5), data.shape
    split = int(np.floor(0.60 * len(data)))
    assert split == 241

    def forecasts(target_col: int, own_col: int, cross_col: int):
        actual, base, augmented = [], [], []
        for i in range(split, len(data)):
            train = data[:i]
            y = train[:, target_col]
            X0 = np.column_stack((np.ones(i), train[:, own_col]))
            X1 = np.column_stack((np.ones(i), train[:, own_col], train[:, cross_col]))
            b0 = np.linalg.lstsq(X0, y, rcond=None)[0]
            b1 = np.linalg.lstsq(X1, y, rcond=None)[0]
            actual.append(data[i, target_col])
            base.append(np.array([1.0, data[i, own_col]]) @ b0)
            augmented.append(np.array([1.0, data[i, own_col], data[i, cross_col]]) @ b1)
        return np.asarray(actual), np.asarray(base), np.asarray(augmented)

    y, p0, p1 = forecasts(3, 2, 1)
    mse0, mse1 = float(np.mean((y-p0)**2)), float(np.mean((y-p1)**2))
    delta = (y-p1)**2 - (y-p0)**2
    rng = np.random.default_rng(SEED)
    boot = np.empty(DRAWS)
    n = len(delta)
    for b in range(DRAWS):
        idx = []
        while len(idx) < n:
            start = int(rng.integers(0, n))
            idx.extend((start+j) % n for j in range(BLOCK))
        boot[b] = np.mean(delta[np.asarray(idx[:n])])
    ci = np.quantile(boot, [0.025, 0.975])
    assert abs(mse0 - 0.00011525420214721075) < 1e-14
    assert abs(mse1 - 0.00011770640422236572) < 1e-14
    assert ci[0] > 0
    print(json.dumps({
        "active_cross_margin": len(active), "active_usdt_label0": active_usdt[0],
        "active_usdt_label2": active_usdt[2], "paired_dates": len(data),
        "training": split, "oos": len(y), "baseline_mse": mse0,
        "augmented_mse": mse1, "delta": mse1-mse0,
        "bootstrap_95": ci.tolist(), "disposition": "TEST_COMPLETED_REJECT"
    }, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: independent_reproduce.py PINNED_ARCHIVE.zip")
    main(sys.argv[1])
