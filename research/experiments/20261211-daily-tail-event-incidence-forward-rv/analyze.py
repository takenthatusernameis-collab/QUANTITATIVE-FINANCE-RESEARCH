#!/usr/bin/env python3
"""Frozen MEXC daily tail-event incidence -> five-session forward RV test.

Uses only the pinned MEXC Futures acquisition ZIP. The selected cohort is the
exact Trend Quality active-cross-margin perpetual predicate. No category or
quote filters are applied. Missing daily bars split return sequences; they are
never bridged.
"""
from __future__ import annotations
import argparse, csv, datetime as dt, gzip, hashlib, io, json, math, pathlib, zipfile
from collections import defaultdict
import numpy as np

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
EXPECTED_RUN = "48133793141"
EXPECTED_CATALOGUE = 1180
EXPECTED_ELIGIBLE = 1167
DAY = 86400
ROBUST_NORMALIZER = 0.6744897501960817
THRESHOLD_MULTIPLIER = 2.5
TRAIN_END = dt.date(2023, 12, 26)
OOS_START = dt.date(2024, 1, 1)
OOS_END = dt.date(2026, 12, 3)
MIN_TRAIN = 100
MIN_OOS = 20
BOOTSTRAP_BLOCK = 7
BOOTSTRAP_REPS = 5000
BOOTSTRAP_SEED = 20261211


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def eligible(record: dict) -> bool:
    try:
        return (int(record.get("futureType", 0)) == 1
                and int(record.get("positionOpenType", 0)) in {2, 3}
                and int(record.get("state", 0)) == 0
                and record.get("apiAllowed") is not False
                and bool(str(record.get("symbol", "")).strip()))
    except (TypeError, ValueError):
        return False


def parse_candle_member(zf: zipfile.ZipFile, member: str, expected_hash: str | None, coverage_row: dict):
    raw_gz = zf.read(member)
    actual = sha256_bytes(raw_gz)
    if expected_hash and actual.lower() != expected_hash.lower():
        raise ValueError(f"candle member hash mismatch: {member}")
    raw = gzip.decompress(raw_gz)
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    required = {"time", "open", "high", "low", "close", "vol", "amount"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError(f"unexpected candle schema: {member}")
    rows = []
    previous = None
    for line_no, row in enumerate(reader, 2):
        ts = int(row["time"])
        vals = {k: float(row[k]) for k in ("open", "high", "low", "close", "vol", "amount")}
        if not all(math.isfinite(v) for v in vals.values()):
            raise ValueError(f"non-finite candle value {member}:{line_no}")
        if ts % DAY or (previous is not None and ts <= previous):
            raise ValueError(f"timestamp invalid/nonmonotonic {member}:{line_no}")
        if min(vals[k] for k in ("open", "high", "low", "close")) <= 0 or min(vals["vol"], vals["amount"]) < 0:
            raise ValueError(f"OHLC/volume out of range {member}:{line_no}")
        if vals["high"] < max(vals["open"], vals["close"], vals["low"]):
            raise ValueError(f"high invariant failure {member}:{line_no}")
        if vals["low"] > min(vals["open"], vals["close"], vals["high"]):
            raise ValueError(f"low invariant failure {member}:{line_no}")
        rows.append((ts, vals["close"]))
        previous = ts
    expected_rows = int(coverage_row.get("candle_rows") or 0)
    if len(rows) != expected_rows:
        raise ValueError(f"candle row-count mismatch for {member}: {len(rows)} != {expected_rows}")
    expected_first = str(coverage_row.get("candle_first_utc") or "")
    expected_last = str(coverage_row.get("candle_last_utc") or "")
    if rows:
        first = dt.datetime.fromtimestamp(rows[0][0], tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        last = dt.datetime.fromtimestamp(rows[-1][0], tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if expected_first and first != expected_first:
            raise ValueError(f"first timestamp mismatch for {member}")
        if expected_last and last != expected_last:
            raise ValueError(f"last timestamp mismatch for {member}")
    return rows, actual


def contiguous_return_runs(rows):
    """Return runs with corresponding UTC candle labels; gaps split a run."""
    runs = []
    current_r, current_labels = [], []
    for (t0, c0), (t1, c1) in zip(rows, rows[1:]):
        if t1 - t0 == DAY:
            current_r.append(math.log(c1 / c0))
            current_labels.append(dt.datetime.fromtimestamp(t1, tz=dt.timezone.utc).date())
        else:
            if current_r:
                runs.append((np.asarray(current_r, dtype=np.float64), current_labels))
            current_r, current_labels = [], []
    if current_r:
        runs.append((np.asarray(current_r, dtype=np.float64), current_labels))
    return runs


def build_symbol_samples(zf, coverage_row):
    member = str(coverage_row.get("candle_file") or "")
    if not member or member not in zf.namelist():
        return [], {"reason": "NO_CANDLE_FILE", "rows": 0, "returns": 0, "samples": 0}
    if coverage_row.get("candle_source_status") not in {"COMPLETED", "REUSED_VALIDATED"}:
        return [], {"reason": "CANDLE_SOURCE_NOT_COMPLETED", "rows": 0, "returns": 0, "samples": 0}
    validation_status = coverage_row.get("candle_validation_status")
    if validation_status not in {"PASS", "PARTIAL_ROW_QUARANTINE"}:
        raise ValueError(f"candle validation status not accepted for {coverage_row.get('symbol')}: {validation_status}")
    if validation_status == "PARTIAL_ROW_QUARANTINE":
        # The validated candle CSV contains only accepted rows. Independently
        # verify the exact quarantine sidecar so malformed rows are auditable.
        quarantine_member = str(coverage_row.get("candle_quarantine_file") or "")
        quarantine_sha = str(coverage_row.get("candle_quarantine_file_sha256") or "")
        if not quarantine_member or quarantine_member not in zf.namelist() or not quarantine_sha:
            raise ValueError(f"missing quarantine evidence for {coverage_row.get('symbol')}")
        if sha256_bytes(zf.read(quarantine_member)).lower() != quarantine_sha.lower():
            raise ValueError(f"quarantine evidence hash mismatch for {coverage_row.get('symbol')}")
    rows, member_sha = parse_candle_member(zf, member, coverage_row.get("candle_file_sha256"), coverage_row)
    samples = []
    n_returns = 0
    for r, labels in contiguous_return_runs(rows):
        n_returns += len(r)
        # i is the known last return at decision t. The 60-return scale window
        # ends 20 observations before t, then the 20-return signal/baseline
        # window ends at t; target uses the following five returns.
        for i in range(79, len(r) - 5):
            ref = np.abs(r[i - 79:i - 19])
            recent = r[i - 19:i + 1]
            future = r[i + 1:i + 6]
            scale = float(np.median(ref)) / ROBUST_NORMALIZER
            rv20 = float(np.mean(recent * recent))
            rv5 = float(np.sum(future * future))
            if not (math.isfinite(scale) and scale > 0 and math.isfinite(rv20) and rv20 > 0 and math.isfinite(rv5) and rv5 > 0):
                continue
            tail_count = int(np.count_nonzero(np.abs(recent) > THRESHOLD_MULTIPLIER * scale))
            label = labels[i]
            if label <= TRAIN_END or (OOS_START <= label <= OOS_END):
                samples.append((label, math.log(rv20), math.log1p(tail_count), math.log(rv5), tail_count))
    return samples, {"reason": "OK", "rows": len(rows), "returns": n_returns, "samples": len(samples), "candle_member_sha256": member_sha}


def fit_ols(x, y):
    beta, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    if rank < x.shape[1]:
        # Keep the frozen design; a rank-deficient symbol contributes the
        # minimum-norm OLS solution rather than being silently re-specified.
        pass
    return beta


def bootstrap_ci(values):
    values = np.asarray(values, dtype=np.float64)
    n = len(values)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    nblocks = int(math.ceil(n / BOOTSTRAP_BLOCK))
    offsets = np.arange(BOOTSTRAP_BLOCK, dtype=np.int64)
    reps = np.empty(BOOTSTRAP_REPS, dtype=np.float64)
    for b in range(BOOTSTRAP_REPS):
        starts = rng.integers(0, n, size=nblocks)
        idx = ((starts[:, None] + offsets[None, :]) % n).reshape(-1)[:n]
        reps[b] = float(np.mean(values[idx]))
    lo, hi = np.quantile(reps, [0.025, 0.975])
    return float(lo), float(hi)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--output-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    archive_sha = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    if archive_sha != EXPECTED_SHA:
        raise SystemExit(f"ZIP SHA mismatch: expected {EXPECTED_SHA}, got {archive_sha}")

    with zipfile.ZipFile(args.archive) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit(f"ZIP CRC failed: {bad}")
        names = set(zf.namelist())
        for required in ("manifest.json", "coverage.csv", "raw/contract_detail.json"):
            if required not in names:
                raise SystemExit(f"missing required member {required}")
        manifest = json.loads(zf.read("manifest.json"))
        if str(manifest.get("run_id")) != EXPECTED_RUN or manifest.get("execution_status") != "COMPLETED":
            raise SystemExit("unexpected source run/execution status")
        if manifest.get("source_acceptance") != "NOT_ESTABLISHED" or manifest.get("historical_universe_acceptance") != "NOT_ESTABLISHED":
            raise SystemExit("unexpected source/historical-universe acceptance state")
        cat_env = json.loads(zf.read("raw/contract_detail.json"))
        if cat_env.get("success") is not True or not isinstance(cat_env.get("data"), list):
            raise SystemExit("raw catalogue API envelope invalid")
        catalogue = cat_env["data"]
        if len(catalogue) != EXPECTED_CATALOGUE:
            raise SystemExit(f"catalogue count mismatch: {len(catalogue)}")
        symbols_all = [str(x.get("symbol", "")).strip() for x in catalogue]
        if len(set(symbols_all)) != len(symbols_all) or not all(symbols_all):
            raise SystemExit("catalogue symbols duplicate or empty")
        if any(int(x.get("futureType", 0)) != 1 for x in catalogue):
            raise SystemExit("source catalogue is not all-perpetual")
        coverage_bytes = zf.read("coverage.csv")
        if sha256_bytes(coverage_bytes) != manifest["coverage_file"]["sha256"]:
            raise SystemExit("coverage SHA mismatch")
        cov = list(csv.DictReader(io.StringIO(coverage_bytes.decode("utf-8"))))
        cov_by_symbol = {r["symbol"]: r for r in cov}
        if len(cov_by_symbol) != len(cov) or set(cov_by_symbol) != set(symbols_all):
            raise SystemExit("coverage does not reconcile one-to-one to catalogue")
        eligible_records = [x for x in catalogue if eligible(x)]
        eligible_symbols = sorted(str(x["symbol"]).strip() for x in eligible_records)
        if len(eligible_symbols) != EXPECTED_ELIGIBLE:
            raise SystemExit(f"eligible count mismatch: {len(eligible_symbols)}")
        symbol_digest = sha256_bytes(("\n".join(eligible_symbols) + "\n").encode())

        all_sample_rows = []
        coverage_audit = {}
        eligible_with_files = 0
        for symbol in eligible_symbols:
            samples, audit = build_symbol_samples(zf, cov_by_symbol[symbol])
            coverage_audit[symbol] = audit
            if audit.get("reason") == "OK":
                eligible_with_files += 1
                all_sample_rows.extend((symbol, *s) for s in samples)

    by_symbol = defaultdict(list)
    for row in all_sample_rows:
        by_symbol[row[0]].append(row)
    oos_rows = []
    symbol_rows = []
    model_ready_symbols = []
    for symbol in eligible_symbols:
        rows = by_symbol.get(symbol, [])
        train = [r for r in rows if r[1] <= TRAIN_END]
        oos = [r for r in rows if OOS_START <= r[1] <= OOS_END]
        if len(train) < MIN_TRAIN or len(oos) < MIN_OOS:
            symbol_rows.append({"symbol": symbol, "train_observations": len(train), "oos_observations": len(oos), "model_status": "READINESS_INSUFFICIENT"})
            continue
        x_b = np.asarray([[1.0, r[2]] for r in train], dtype=np.float64)
        x_a = np.asarray([[1.0, r[2], r[3]] for r in train], dtype=np.float64)
        y = np.asarray([r[4] for r in train], dtype=np.float64)
        beta_b = fit_ols(x_b, y)
        beta_a = fit_ols(x_a, y)
        oos_x_b = np.asarray([[1.0, r[2]] for r in oos], dtype=np.float64)
        oos_x_a = np.asarray([[1.0, r[2], r[3]] for r in oos], dtype=np.float64)
        pred_b_log = np.clip(oos_x_b @ beta_b, -700, 700)
        pred_a_log = np.clip(oos_x_a @ beta_a, -700, 700)
        pred_b = np.exp(pred_b_log)
        pred_a = np.exp(pred_a_log)
        for j, r in enumerate(oos):
            symbol_name, date, logrv20, logtail, logtarget, tail_count = r
            target = math.exp(logtarget)
            q_b = math.log(float(pred_b[j])) + target / float(pred_b[j])
            q_a = math.log(float(pred_a[j])) + target / float(pred_a[j])
            oos_rows.append({
                "symbol": symbol, "date": date.isoformat(), "log_target": logtarget,
                "baseline_log_forecast": float(pred_b_log[j]), "augmented_log_forecast": float(pred_a_log[j]),
                "baseline_qlike": q_b, "augmented_qlike": q_a,
                "baseline_log_sq_error": (logtarget - float(pred_b_log[j])) ** 2,
                "augmented_log_sq_error": (logtarget - float(pred_a_log[j])) ** 2,
                "tail_event_count_20": tail_count, "log_rv20": logrv20,
            })
        symbol_rows.append({
            "symbol": symbol, "train_observations": len(train), "oos_observations": len(oos),
            "beta_baseline_intercept": float(beta_b[0]), "beta_baseline_log_rv20": float(beta_b[1]),
            "beta_augmented_intercept": float(beta_a[0]), "beta_augmented_log_rv20": float(beta_a[1]),
            "beta_augmented_log1p_tail_count": float(beta_a[2]), "model_status": "MODEL_READY",
            "train_tail_events": int(sum(r[5] for r in train)),
        })
        model_ready_symbols.append(symbol)

    if not oos_rows:
        raise SystemExit("no OOS rows after frozen readiness gate")
    by_date = defaultdict(list)
    for r in oos_rows:
        by_date[r["date"]].append(r)
    date_rows = []
    for date in sorted(by_date):
        rr = by_date[date]
        date_rows.append({
            "date": date, "symbols": len(rr),
            "baseline_mean_qlike": float(np.mean([x["baseline_qlike"] for x in rr])),
            "augmented_mean_qlike": float(np.mean([x["augmented_qlike"] for x in rr])),
            "improvement_baseline_minus_augmented": float(np.mean([x["baseline_qlike"] - x["augmented_qlike"] for x in rr])),
            "baseline_log_rmse": float(math.sqrt(np.mean([x["baseline_log_sq_error"] for x in rr]))),
            "augmented_log_rmse": float(math.sqrt(np.mean([x["augmented_log_sq_error"] for x in rr]))),
        })
    improvement = np.asarray([r["improvement_baseline_minus_augmented"] for r in date_rows], dtype=np.float64)
    ci_low, ci_high = bootstrap_ci(improvement)
    mean_improvement = float(np.mean(improvement))
    base_qlike = float(np.mean([r["baseline_mean_qlike"] for r in date_rows]))
    aug_qlike = float(np.mean([r["augmented_mean_qlike"] for r in date_rows]))
    base_rmse = float(np.mean([r["baseline_log_rmse"] for r in date_rows]))
    aug_rmse = float(np.mean([r["augmented_log_rmse"] for r in date_rows]))
    if mean_improvement > 0 and ci_low > 0 and aug_rmse <= base_rmse * 1.01:
        disposition = "TEST_COMPLETED_ADVANCE"
    elif mean_improvement < 0 and ci_high < 0:
        disposition = "TEST_COMPLETED_REJECT"
    else:
        disposition = "TEST_COMPLETED_INCONCLUSIVE"
    yearly = {}
    for year in sorted({r["date"][:4] for r in date_rows}):
        yy = [r for r in date_rows if r["date"].startswith(year)]
        yearly[year] = {
            "dates": len(yy), "mean_baseline_minus_augmented_qlike": float(np.mean([r["improvement_baseline_minus_augmented"] for r in yy])),
            "baseline_qlike": float(np.mean([r["baseline_mean_qlike"] for r in yy])),
            "augmented_qlike": float(np.mean([r["augmented_mean_qlike"] for r in yy])),
        }

    date_csv = args.output_dir / "oos_date_results.csv"
    with date_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(date_rows[0].keys()), lineterminator="\n")
        w.writeheader(); w.writerows(date_rows)
    symbol_csv = args.output_dir / "symbol_results.csv"
    with symbol_csv.open("w", newline="", encoding="utf-8") as f:
        fields = sorted({k for r in symbol_rows for k in r})
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader(); w.writerows(sorted(symbol_rows, key=lambda x:x["symbol"]))
    result = {
        "task_id": "MEXC-NEXT-HYPOTHESIS-AFTER-VOL-OF-VOL-2026-12-11",
        "hypothesis": "Past daily tail-event incidence improves five-session forward realized-variance forecasts beyond trailing RV20.",
        "claim_class": "FORECAST_ONLY_NOT_TRADING_ALPHA",
        "disposition": disposition,
        "source": {"run_id": EXPECTED_RUN, "artifact_id": 16212166674, "zip_sha256": archive_sha,
                   "catalogue_snapshot_id": manifest.get("catalogue_snapshot_id"),
                   "source_commit_sha": manifest.get("source_commit_sha"),
                   "catalogue_records": len(catalogue), "eligible_contracts": len(eligible_symbols),
                   "eligible_symbol_sha256": symbol_digest, "eligible_symbols_with_candle_files": eligible_with_files,
                   "eligible_symbols_with_model_ready_samples": len(model_ready_symbols),
                   "source_acceptance": "NOT_ESTABLISHED", "historical_universe_acceptance": "NOT_ESTABLISHED"},
        "design": {"reference_scale_returns": 60, "reference_window": "t-79..t-20", "robust_normalizer": ROBUST_NORMALIZER,
                   "threshold_sigma_multiple": THRESHOLD_MULTIPLIER, "event_window_returns": 20,
                   "event_window": "t-19..t", "signal": "log1p(count(abs(r)>2.5*median(abs(reference_60))/0.67448975))",
                   "baseline": "log(mean(r[t-19:t]^2))", "target": "log(sum(r[t+1:t+5]^2))",
                   "train_end": TRAIN_END.isoformat(), "oos_start": OOS_START.isoformat(), "oos_end": OOS_END.isoformat(),
                   "min_train_observations": MIN_TRAIN, "min_oos_observations": MIN_OOS,
                   "missing_dates_bridged": False, "category_filter": False, "quote_filter": False},
        "sample": {"symbols_with_any_samples": len(by_symbol), "model_ready_symbols": len(model_ready_symbols),
                   "train_observations_total": int(sum(x["train_observations"] for x in symbol_rows if x["model_status"]=="MODEL_READY")),
                   "oos_symbol_date_observations": len(oos_rows), "oos_dates": len(date_rows),
                   "model_readiness_insufficient_symbols": sum(x["model_status"]!="MODEL_READY" for x in symbol_rows),
                   "oos_date_min_symbols": min(r["symbols"] for r in date_rows), "oos_date_max_symbols": max(r["symbols"] for r in date_rows)},
        "primary_metric": {"name": "date_first_mean_QLIKE", "baseline": base_qlike, "augmented": aug_qlike,
                           "improvement_baseline_minus_augmented": mean_improvement,
                           "relative_improvement_pct_of_abs_baseline": 100.0 * mean_improvement / abs(base_qlike) if base_qlike else None,
                           "circular_7_date_block_bootstrap_95pct_ci": [ci_low, ci_high],
                           "bootstrap_reps": BOOTSTRAP_REPS, "bootstrap_seed": BOOTSTRAP_SEED},
        "secondary_metric": {"name": "date_first_mean_log_RMSE", "baseline": base_rmse, "augmented": aug_rmse,
                             "relative_change_pct": 100.0 * (aug_rmse / base_rmse - 1.0) if base_rmse else None},
        "yearly_oos": yearly,
        "files": {"oos_date_results_csv": "oos_date_results.csv", "symbol_results_csv": "symbol_results.csv"},
        "limitations": ["Daily exceedances are a proxy for large daily moves, not formally identified high-frequency jumps.",
                        "The cohort is selected from the current MEXC catalogue; historical membership and survivorship are unresolved.",
                        "The in-session design and selected current-catalogue cohort make the evidence exploratory/non-confirmatory.",
                        "A forecast improvement is not realized portfolio alpha or causal evidence."],
        "validated_promotable_trading_alpha_established": False,
    }
    result["files"]["oos_date_results_csv_sha256"] = sha256_bytes(date_csv.read_bytes())
    result["files"]["symbol_results_csv_sha256"] = sha256_bytes(symbol_csv.read_bytes())
    result_path = args.output_dir / "results.json"
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
