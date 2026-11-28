
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import io
import json
import math
import os
import random
import re
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path

HYPOTHESIS_ID = "QFR-2026-11-28-TERM-SPREAD-VOL-INDUSTRY-DISPERSION-01"
FRENCH_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_daily_CSV.zip"
TREASURY_URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
START_DATE = date(1990, 1, 1)
FRENCH_MAX_AGE_DAYS = 120
TREASURY_MAX_AGE_DAYS = 7
MIN_PORTFOLIOS = 45
EXPECTED_PORTFOLIOS = 49
MIN_COVERAGE = 0.95
MIN_OVERLAP_DATES = 5000
MIN_TEST_ROWS = 1000
BOOTSTRAP_REPS = 2000
BOOTSTRAP_BLOCK = 20

def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QFR-Research/1.0 (reproducible public-data research)",
            "Accept": "*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()

def _parse_ymd(value: str) -> date:
    return date.fromisoformat(value.strip()[:10])

def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]

def _as_float(value: str | None) -> float | None:
    if value is None:
        return None
    token = value.strip()
    if not token or token in {".", "NA", "N/A", "null"}:
        return None
    try:
        number = float(token)
    except ValueError:
        return None
    return number if math.isfinite(number) else None

def parse_treasury_xml(raw: bytes) -> dict[date, float]:
    root = ET.fromstring(raw)
    output: dict[date, float] = {}
    for entry in root.iter():
        if _local_name(entry.tag) != "entry":
            continue
        fields: dict[str, str | None] = {}
        for element in entry.iter():
            name = _local_name(element.tag)
            if name in {"NEW_DATE", "BC_2YEAR", "BC_10YEAR"}:
                fields[name] = element.text
        if not all(fields.get(k) for k in ("NEW_DATE", "BC_2YEAR", "BC_10YEAR")):
            continue
        day = _parse_ymd(fields["NEW_DATE"] or "")
        two = _as_float(fields["BC_2YEAR"])
        ten = _as_float(fields["BC_10YEAR"])
        if two is None or ten is None:
            continue
        if day in output:
            raise ValueError(f"duplicate Treasury date {day.isoformat()}")
        output[day] = ten - two
    return output

def parse_french_daily(raw: bytes) -> tuple[dict[date, list[float | None]], list[str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith((".csv", ".txt"))]
        if not members:
            raise ValueError("French archive contains no CSV/TXT member")
        text = archive.read(members[0]).decode("latin-1")
    lines = text.splitlines()
    marker = next(
        (i for i, line in enumerate(lines)
         if "average value weighted returns -- daily" in line.lower()),
        None,
    )
    if marker is None:
        raise ValueError("French archive lacks value-weighted daily section")
    header_index = None
    header: list[str] = []
    for i in range(marker + 1, len(lines)):
        if not lines[i].strip():
            continue
        row = next(csv.reader([lines[i]]))
        if len(row) >= EXPECTED_PORTFOLIOS + 1 and not re.fullmatch(r"\d{8}", row[0].strip()):
            header_index, header = i, [x.strip() for x in row[1:]]
            break
    if header_index is None or len(header) != EXPECTED_PORTFOLIOS:
        raise ValueError(f"expected {EXPECTED_PORTFOLIOS} industry columns; found {len(header)}")
    output: dict[date, list[float | None]] = {}
    started = False
    for line in lines[header_index + 1:]:
        if not line.strip():
            if started:
                break
            continue
        row = next(csv.reader([line]))
        if not row or not re.fullmatch(r"\d{8}", row[0].strip()):
            if started:
                break
            continue
        started = True
        day = datetime.strptime(row[0].strip(), "%Y%m%d").date()
        if day in output:
            raise ValueError(f"duplicate French portfolio date {day.isoformat()}")
        values: list[float | None] = []
        for token in row[1:EXPECTED_PORTFOLIOS + 1]:
            value = _as_float(token)
            if value is not None and value in {-99.99, -999.0, -999.99}:
                value = None
            values.append(value)
        if len(values) != EXPECTED_PORTFOLIOS:
            raise ValueError(f"bad return row width on {day.isoformat()}")
        output[day] = values
    if not output:
        raise ValueError("French daily table contained no observations")
    return output, header

def fetch_treasury_year(year: int) -> tuple[int, dict[date, float], str, str]:
    url = f"{TREASURY_URL}?data=daily_treasury_yield_curve&field_tdr_date_value={year}"
    raw = fetch_bytes(url)
    rows = parse_treasury_xml(raw)
    if not rows:
        raise RuntimeError(f"Treasury yield curve returned no valid 2Y/10Y rows for {year}")
    return year, rows, hashlib.sha256(raw).hexdigest(), url

def fetch_treasury_history(end_year: int) -> tuple[dict[date, float], dict[str, str], list[str]]:
    years = list(range(1990, end_year + 1))
    results: dict[date, float] = {}
    hashes: dict[str, str] = {}
    urls: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(fetch_treasury_year, year) for year in years]
        for future in concurrent.futures.as_completed(futures):
            year, rows, digest, url = future.result()
            for day, slope in rows.items():
                if day in results:
                    raise ValueError(f"duplicate Treasury date across years: {day.isoformat()}")
                results[day] = slope
            hashes[str(year)] = digest
            urls.append(url)
    return results, dict(sorted(hashes.items())), sorted(urls)

def _mean(values: list[float]) -> float:
    return sum(values) / len(values)

def _variance(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    center = _mean(values)
    return sum((x - center) ** 2 for x in values) / len(values)

def _log_positive(value: float) -> float:
    return math.log(max(value, 1e-12))

def summarize_industry_rows(rows: dict[date, list[float | None]]) -> tuple[dict[date, float | None], dict[date, float | None], dict[str, int | float]]:
    cross_var: dict[date, float | None] = {}
    cross_mean: dict[date, float | None] = {}
    valid_counts = []
    for day, row in rows.items():
        valid = [x for x in row if x is not None]
        valid_counts.append(len(valid))
        if len(valid) < MIN_PORTFOLIOS:
            cross_var[day] = None
            cross_mean[day] = None
        else:
            cross_var[day] = _variance(valid)
            cross_mean[day] = _mean(valid)
    stats = {
        "portfolio_count": EXPECTED_PORTFOLIOS,
        "minimum_valid_portfolios": min(valid_counts) if valid_counts else 0,
        "median_valid_portfolios": sorted(valid_counts)[len(valid_counts) // 2] if valid_counts else 0,
        "valid_coverage_fraction": sum(x >= MIN_PORTFOLIOS for x in valid_counts) / len(valid_counts) if valid_counts else 0.0,
    }
    return cross_var, cross_mean, stats

def build_samples(
    industry_rows: dict[date, list[float | None]],
    treasury_spread: dict[date, float],
    start_date: date = START_DATE,
) -> list[dict]:
    cross_var, cross_mean, _ = summarize_industry_rows(industry_rows)
    dates = sorted(day for day in industry_rows if day >= start_date)
    samples = []
    for i in range(21, len(dates) - 5):
        history = dates[i - 20:i]
        future = dates[i + 1:i + 6]
        if any(cross_var.get(day) is None or cross_mean.get(day) is None for day in history + future):
            continue
        spread_window = dates[i - 21:i]
        if any(day not in treasury_spread for day in spread_window):
            continue
        past_var5 = [cross_var[day] for day in dates[i - 5:i]]
        past_var20 = [cross_var[day] for day in history]
        market_mean20 = [cross_mean[day] for day in history]
        spread_changes = [
            treasury_spread[spread_window[j]] - treasury_spread[spread_window[j - 1]]
            for j in range(1, len(spread_window))
        ]
        x = [
            _log_positive(_mean(past_var5)),
            _log_positive(_mean(past_var20)),
            _log_positive(_variance(market_mean20)),
            _log_positive(_variance(spread_changes)),
        ]
        y = _log_positive(_mean([cross_var[day] for day in future]))
        samples.append({"date": dates[i].isoformat(), "index": i, "x": x, "y": y})
    return samples

def split_samples(samples: list[dict], date_count: int) -> dict[str, list[dict]]:
    first = int(date_count * 0.60)
    second = int(date_count * 0.80)
    return {
        "train": [s for s in samples if s["index"] + 5 < first],
        "validation": [s for s in samples if first <= s["index"] and s["index"] + 5 < second],
        "test": [s for s in samples if s["index"] >= second],
    }

def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    n = len(vector)
    a = [matrix[i][:] + [vector[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise ValueError("singular OLS normal matrix")
        a[col], a[pivot] = a[pivot], a[col]
        scale = a[col][col]
        a[col] = [v / scale for v in a[col]]
        for row in range(n):
            if row == col:
                continue
            factor = a[row][col]
            a[row] = [a[row][k] - factor * a[col][k] for k in range(n + 1)]
    return [a[i][-1] for i in range(n)]

def fit_ols(train: list[dict], feature_count: int) -> dict:
    if len(train) <= feature_count + 2:
        raise ValueError("insufficient training rows for OLS")
    columns = [[row["x"][j] for row in train] for j in range(feature_count)]
    means = [_mean(col) for col in columns]
    scales = [math.sqrt(_variance(col)) for col in columns]
    if any(scale < 1e-12 for scale in scales):
        raise ValueError("constant predictor in OLS")
    design = [[1.0] + [(row["x"][j] - means[j]) / scales[j] for j in range(feature_count)] for row in train]
    target = [row["y"] for row in train]
    p = feature_count + 1
    xtx = [[sum(x[i] * x[j] for x in design) for j in range(p)] for i in range(p)]
    xty = [sum(x[i] * y for x, y in zip(design, target)) for i in range(p)]
    return {"beta": _solve(xtx, xty), "means": means, "scales": scales}

def predict(model: dict, row: dict, feature_count: int) -> float:
    x = [1.0] + [(row["x"][j] - model["means"][j]) / model["scales"][j] for j in range(feature_count)]
    return sum(a * b for a, b in zip(model["beta"], x))

def rmse(actual: list[float], predicted: list[float]) -> float:
    return math.sqrt(_mean([(a - p) ** 2 for a, p in zip(actual, predicted)]))

def block_bootstrap_ci(differences: list[float], reps: int = BOOTSTRAP_REPS, block: int = BOOTSTRAP_BLOCK, seed: int = 20261128) -> tuple[float, float, float]:
    if len(differences) < block:
        raise ValueError("test sample is shorter than bootstrap block")
    rng = random.Random(seed)
    n = len(differences)
    estimates = []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            start = rng.randrange(0, n - block + 1)
            sample.extend(differences[start:start + block])
        sample = sample[:n]
        estimates.append(_mean(sample))
    estimates.sort()
    return _mean(differences), estimates[int(0.025 * reps)], estimates[min(reps - 1, int(0.975 * reps))]

def run_analysis(industry_rows: dict[date, list[float | None]], treasury_spread: dict[date, float], french_hash: str, treasury_hashes: dict[str, str], retrieved_at: datetime | None = None) -> dict:
    now = retrieved_at or datetime.now(timezone.utc)
    industry_dates = sorted(day for day in industry_rows if day >= START_DATE)
    coverage_rows = {day: industry_rows[day] for day in industry_dates}
    _, _, coverage = summarize_industry_rows(coverage_rows)
    if not industry_dates or not treasury_spread:
        raise ValueError("empty industry or Treasury history")
    latest_industry = max(industry_dates)
    latest_treasury = max(treasury_spread)
    age_industry = (now.date() - latest_industry).days
    age_treasury = (now.date() - latest_treasury).days
    overlap_dates = [day for day in industry_dates if day in treasury_spread]
    overlap_fraction = len(overlap_dates) / len(industry_dates) if industry_dates else 0.0
    checks = {
        "exactly_49_industry_columns": coverage["portfolio_count"] == EXPECTED_PORTFOLIOS,
        "at_least_5000_daily_industry_rows_since_1990": len(industry_dates) >= MIN_OVERLAP_DATES,
        "industry_data_fresh_within_120_days": 0 <= age_industry <= FRENCH_MAX_AGE_DAYS,
        "treasury_data_fresh_within_7_days": 0 <= age_treasury <= TREASURY_MAX_AGE_DAYS,
        "at_least_5000_overlapping_dates": len(overlap_dates) >= MIN_OVERLAP_DATES,
        "treasury_overlap_at_least_95_percent": overlap_fraction >= MIN_COVERAGE,
        "at_least_95_percent_of_industry_dates_have_45_valid_portfolios": coverage["valid_coverage_fraction"] >= MIN_COVERAGE,
    }
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "retrieved_at_utc": now.isoformat(timespec="seconds"),
        "execution_status": "COMPLETED",
        "source_acceptance": "ACCEPTED" if all(checks.values()) else "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "disposition": "INCONCLUSIVE/INFEASIBLE",
        "sources": {
            "french_url": FRENCH_URL,
            "french_sha256": french_hash,
            "french_first_date_since_1990": min(industry_dates).isoformat(),
            "french_last_date": latest_industry.isoformat(),
            "french_rows_since_1990": len(industry_dates),
            "treasury_year_sha256": treasury_hashes,
            "treasury_observations": len(treasury_spread),
            "treasury_first_date": min(treasury_spread).isoformat(),
            "treasury_last_date": latest_treasury.isoformat(),
        },
        "coverage": {
            **coverage,
            "industry_rows_since_1990": len(industry_dates),
            "overlap_dates": len(overlap_dates),
            "treasury_overlap_fraction": overlap_fraction,
            "latest_industry_age_days": age_industry,
            "latest_treasury_age_days": age_treasury,
        },
        "acceptance_checks": checks,
        "errors": [],
    }
    if not all(checks.values()):
        result["errors"].append("One or more frozen source-acceptance checks failed; no model was fit.")
        return result

    samples = build_samples(industry_rows, treasury_spread)
    splits = split_samples(samples, len(industry_dates))
    train, validation, test = splits["train"], splits["validation"], splits["test"]
    result["sample_counts"] = {name: len(rows) for name, rows in splits.items()}
    result["sample_dates"] = {
        name: {"first": rows[0]["date"], "last": rows[-1]["date"]} if rows else None
        for name, rows in splits.items()
    }
    if len(test) < MIN_TEST_ROWS or len(train) < 1000 or len(validation) < 500:
        result["backtest_status"] = "NOT_RUN_INSUFFICIENT_SAMPLE"
        result["disposition"] = "INCONCLUSIVE — insufficient chronological sample"
        return result

    baseline = fit_ols(train, 3)
    augmented = fit_ols(train, 4)
    metrics = {}
    test_differences = []
    for name, rows in splits.items():
        actual = [r["y"] for r in rows]
        pred_base = [predict(baseline, r, 3) for r in rows]
        pred_aug = [predict(augmented, r, 4) for r in rows]
        rmse_base, rmse_aug = rmse(actual, pred_base), rmse(actual, pred_aug)
        metrics[name] = {
            "baseline_rmse": rmse_base,
            "augmented_rmse": rmse_aug,
            "rmse_improvement_fraction": 1.0 - rmse_aug / rmse_base if rmse_base else 0.0,
        }
        if name == "test":
            test_differences = [(a - p0) ** 2 - (a - p1) ** 2 for a, p0, p1 in zip(actual, pred_base, pred_aug)]
            train_mean = _mean([r["y"] for r in train])
            sst = sum((a - train_mean) ** 2 for a in actual)
            sse = sum((a - p1) ** 2 for a, p1 in zip(actual, pred_aug))
            metrics[name]["augmented_oos_r2_vs_train_mean"] = 1.0 - sse / sst if sst else None
    diff_mean, ci_low, ci_high = block_bootstrap_ci(test_differences)
    coefficient = augmented["beta"][4]
    criteria = {
        "validation_rmse_improvement_at_least_1_percent": metrics["validation"]["rmse_improvement_fraction"] >= 0.01,
        "test_rmse_improvement_at_least_1_percent": metrics["test"]["rmse_improvement_fraction"] >= 0.01,
        "test_block_bootstrap_ci_strictly_positive": ci_low > 0.0,
        "standardized_term_spread_volatility_coefficient_positive": coefficient > 0.0,
    }
    supported = all(criteria.values())
    result.update({
        "backtest_status": "COMPLETED",
        "disposition": "SUPPORTED_FORECAST_SIGNAL" if supported else "REJECTED — frozen forecasting specification",
        "metrics": metrics,
        "inference": {
            "mean_test_baseline_minus_augmented_squared_error": diff_mean,
            "block_length": BOOTSTRAP_BLOCK,
            "replications": BOOTSTRAP_REPS,
            "ci95_low": ci_low,
            "ci95_high": ci_high,
            "standardized_term_spread_volatility_coefficient": coefficient,
        },
        "decision_criteria": criteria,
        "limitations": [
            "The portfolio source is a reconstructed current vintage; historical portfolio returns may be revised by the provider.",
            "The 49 portfolios are a broad industry-return panel, not individual security returns.",
            "This is a forecast test, not a trading strategy or profitability claim.",
        ],
    })
    return result

def run() -> dict:
    now = datetime.now(timezone.utc)
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "retrieved_at_utc": now.isoformat(timespec="seconds"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "disposition": "INCONCLUSIVE/INFEASIBLE",
        "errors": [],
    }
    try:
        french_raw = fetch_bytes(FRENCH_URL)
        french_hash = hashlib.sha256(french_raw).hexdigest()
        industry_rows, headers = parse_french_daily(french_raw)
        if len(headers) != EXPECTED_PORTFOLIOS:
            raise ValueError(f"expected 49 portfolio columns, got {len(headers)}")
        treasury, treasury_hashes, treasury_urls = fetch_treasury_history(now.year)
        result = run_analysis(industry_rows, treasury, french_hash, treasury_hashes, now)
        result["sources"]["treasury_urls"] = treasury_urls
        result["sources"]["treasury_year_count"] = len(treasury_hashes)
        result["sources"]["french_archive_size_bytes"] = len(french_raw)
    except Exception as exc:
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    return result

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = [
        "# Term-spread volatility and industry dispersion",
        "",
        f"- hypothesis_id: {result.get('hypothesis_id')}",
        f"- execution_status: {result.get('execution_status')}",
        f"- source_acceptance: {result.get('source_acceptance')}",
        f"- backtest_status: {result.get('backtest_status')}",
        f"- disposition: {result.get('disposition')}",
        f"- coverage: {result.get('coverage')}",
        f"- sample_counts: {result.get('sample_counts')}",
        f"- metrics: {result.get('metrics')}",
        f"- errors: {result.get('errors')}",
        "",
    ]
    text = "\n".join(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(text)
    print(text, flush=True)
    return 0 if result.get("execution_status") == "COMPLETED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
