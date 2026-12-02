#!/usr/bin/env python3
"""Bounded source-only screen for Cboe implied-correlation term structure and French industry returns.

No model is fitted and no backtest is run. Publicly accessible historical files are
hashed and summarized only; raw market-data bodies are not committed or redistributed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

SCREEN_ID = "QFR-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-SOURCE-PREFLIGHT"
CBOE_BASE = "https://cdn.cboe.com/api/global/us_indices/daily_prices"
CBOE_URLS = {
    "COR1M": f"{CBOE_BASE}/COR1M_History.csv",
    "COR1Y": f"{CBOE_BASE}/COR1Y_History.csv",
}
FRENCH_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_daily_CSV.zip"
LIVE_START = date(2022, 3, 18)
EXPECTED_PORTFOLIOS = 49
MIN_VALID_PORTFOLIOS = 45
MIN_TARGET_COVERAGE = 0.95
MIN_LIVE_OBSERVATIONS = 700
MIN_OVERLAP_DATES = 700
CBOE_MAX_AGE_DAYS = 7
FRENCH_MAX_AGE_DAYS = 120


def fetch_response(url: str, timeout: int = 60) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QFR-Research/1.0 (reproducible public-data research)",
            "Accept": "*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
        return {
            "status": response.status,
            "body": body,
            "url": response.geturl(),
            "headers": dict(response.headers.items()),
        }


def parse_date(value: str) -> date:
    token = value.strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(token, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unsupported date value: {value!r}")


def parse_cboe_history(raw: bytes, symbol: str, live_start: date = LIVE_START) -> tuple[dict, dict[date, float]]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError(f"{symbol}: CSV has no header")
    normalized = {name.strip().upper(): name for name in reader.fieldnames if name}
    required = {"DATE", "OPEN", "HIGH", "LOW", "CLOSE"}
    missing = sorted(required - set(normalized))
    if missing:
        raise ValueError(f"{symbol}: missing required columns {missing}")

    values: dict[date, float] = {}
    invalid_rows = invalid_live_rows = invalid_pre_live_rows = invalid_unclassified_rows = 0
    duplicate_dates = duplicate_live_dates = total_rows = 0
    invalid_examples = []
    for row in reader:
        if not row or not any((value or "").strip() for value in row.values()):
            continue
        total_rows += 1
        try:
            day = parse_date(row.get(normalized["DATE"], "") or "")
        except (ValueError, TypeError):
            invalid_rows += 1
            invalid_unclassified_rows += 1
            if len(invalid_examples) < 20:
                invalid_examples.append({"date": None, "scope": "unclassified", "reason": "unparseable date"})
            continue
        try:
            ohlc = [
                float((row.get(normalized[key], "") or "").strip())
                for key in ("OPEN", "HIGH", "LOW", "CLOSE")
            ]
            if not all(math.isfinite(value) and 0.0 <= value <= 100.0 for value in ohlc):
                raise ValueError("non-finite or out-of-range index value")
        except (ValueError, TypeError):
            invalid_rows += 1
            scope = "live" if day >= live_start else "pre_live"
            if scope == "live":
                invalid_live_rows += 1
            else:
                invalid_pre_live_rows += 1
            if len(invalid_examples) < 20:
                invalid_examples.append({"date": day.isoformat(), "scope": scope, "reason": "invalid OHLC"})
            continue
        if day in values:
            duplicate_dates += 1
            if day >= live_start:
                duplicate_live_dates += 1
            continue
        values[day] = ohlc[3]

    ordered = dict(sorted(values.items()))
    live = {day: value for day, value in ordered.items() if day >= live_start}
    summary = {
        "symbol": symbol,
        "headers": [name.strip() for name in reader.fieldnames],
        "total_rows": total_rows,
        "valid_rows": len(ordered),
        "invalid_rows": invalid_rows,
        "invalid_live_rows": invalid_live_rows,
        "invalid_pre_live_rows": invalid_pre_live_rows,
        "invalid_unclassified_rows": invalid_unclassified_rows,
        "invalid_examples": invalid_examples,
        "duplicate_dates": duplicate_dates,
        "duplicate_live_dates": duplicate_live_dates,
        "first_date": min(ordered).isoformat() if ordered else None,
        "last_date": max(ordered).isoformat() if ordered else None,
        "live_start_date": live_start.isoformat(),
        "live_observations": len(live),
        "first_live_date": min(live).isoformat() if live else None,
        "last_live_date": max(live).isoformat() if live else None,
        "live_min_close": min(live.values()) if live else None,
        "live_max_close": max(live.values()) if live else None,
    }
    return summary, live


def _as_float(value: str | None) -> float | None:
    if value is None:
        return None
    token = value.strip()
    if not token or token.upper() in {"NA", "N/A", "NULL", "."}:
        return None
    try:
        number = float(token)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def parse_french_daily(raw: bytes) -> tuple[dict[date, list[float | None]], list[str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [
            name for name in archive.namelist()
            if name.lower().endswith((".csv", ".txt"))
        ]
        if not members:
            raise ValueError("French archive contains no CSV/TXT member")
        preferred = next(
            (name for name in members if "49_industry_portfolios_daily" in name.lower()),
            members[0],
        )
        text = archive.read(preferred).decode("latin-1")

    lines = text.splitlines()
    marker = next(
        (
            index for index, line in enumerate(lines)
            if "average value weighted returns -- daily" in line.lower()
        ),
        None,
    )
    if marker is None:
        raise ValueError("French archive lacks the average value-weighted daily section")

    header_index = None
    header: list[str] = []
    for index in range(marker + 1, len(lines)):
        if not lines[index].strip():
            continue
        row = next(csv.reader([lines[index]]))
        if len(row) >= EXPECTED_PORTFOLIOS + 1 and not row[0].strip().isdigit():
            header_index = index
            header = [item.strip() for item in row[1:]]
            break
    if header_index is None or len(header) != EXPECTED_PORTFOLIOS:
        raise ValueError(
            f"expected {EXPECTED_PORTFOLIOS} industry columns; found {len(header)}"
        )

    output: dict[date, list[float | None]] = {}
    started = False
    for line in lines[header_index + 1:]:
        if not line.strip():
            if started:
                break
            continue
        row = next(csv.reader([line]))
        if not row or len(row[0].strip()) != 8 or not row[0].strip().isdigit():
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


def _validate_provenance(source_sha: str, source_comment_id: str, source_control_pr: str, source_actor: str) -> None:
    if len(source_sha) != 40 or any(char not in "0123456789abcdef" for char in source_sha):
        raise ValueError("source_sha must be a lowercase 40-character commit SHA")
    if source_control_pr != "15" or source_actor != "takenthatusernameis-collab":
        raise ValueError("dispatch provenance does not match the fixed control surface")
    if not source_comment_id.isdigit():
        raise ValueError("source_comment_id must be numeric")


def run_preflight(
    source_sha: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    run_id: str,
    fetcher=fetch_response,
    today: date | None = None,
) -> dict:
    _validate_provenance(source_sha, source_comment_id, source_control_pr, source_actor)
    retrieved_date = today or datetime.now(timezone.utc).date()
    errors: list[dict] = []
    files: dict[str, dict] = {}
    cboe_series: dict[str, dict[date, float]] = {}
    target_rows: dict[date, list[float | None]] = {}
    target_industries: list[str] = []

    for symbol, url in CBOE_URLS.items():
        try:
            response = fetcher(url)
            if response.get("status") != 200:
                raise RuntimeError(f"HTTP {response.get('status')}")
            raw = response["body"]
            summary, values = parse_cboe_history(raw, symbol)
            headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
            files[symbol] = {
                "url": response.get("url", url),
                "requested_url": url,
                "http_status": response["status"],
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "content_type": headers.get("content-type"),
                "etag": headers.get("etag"),
                "last_modified": headers.get("last-modified"),
                "statistics": summary,
            }
            cboe_series[symbol] = values
        except Exception as exc:
            errors.append({
                "source": symbol,
                "url": url,
                "error": f"{type(exc).__name__}: {exc}",
            })

    try:
        response = fetcher(FRENCH_URL)
        if response.get("status") != 200:
            raise RuntimeError(f"HTTP {response.get('status')}")
        raw = response["body"]
        target_rows, target_industries = parse_french_daily(raw)
        headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
        files["FRENCH_49_INDUSTRIES"] = {
            "url": response.get("url", FRENCH_URL),
            "requested_url": FRENCH_URL,
            "http_status": response["status"],
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "content_type": headers.get("content-type"),
            "etag": headers.get("etag"),
            "last_modified": headers.get("last-modified"),
            "statistics": {
                "portfolio_count": len(target_industries),
                "first_date": min(target_rows).isoformat() if target_rows else None,
                "last_date": max(target_rows).isoformat() if target_rows else None,
                "observation_dates": len(target_rows),
            },
        }
    except Exception as exc:
        errors.append({
            "source": "FRENCH_49_INDUSTRIES",
            "url": FRENCH_URL,
            "error": f"{type(exc).__name__}: {exc}",
        })

    result = {
        "screen_id": SCREEN_ID,
        "candidate_hypothesis_id": "QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01",
        "execution_status": "ERROR" if errors else "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "feature_source_status": "NOT_ASSESSED",
        "target_source_status": "NOT_ASSESSED",
        "backtest_status": "NOT_RUN",
        "hypothesis_status": "NOT_ADMITTED",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "retrieved_date_utc": retrieved_date.isoformat(),
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "live_data_start": LIVE_START.isoformat(),
        "sources": files,
        "errors": errors,
        "acceptance_gates": {
            "cboe_public_files_retrieved_and_parsed": "PENDING",
            "cboe_live_launch_date_and_history_coverage": "PENDING",
            "cboe_date_alignment": "PENDING",
            "french_49_industry_schema_and_coverage": "PENDING",
            "minimum_common_sample": "PENDING",
            "historical_first_publication_time": "UNKNOWN",
            "historical_revision_policy": "UNKNOWN",
            "data_license_for_research_use": "REVIEW_REQUIRED",
            "target_universe_alignment": "PROXY_MISMATCH_REQUIRES_REVIEW",
        },
        "source_rejection_reasons": [],
    }

    if errors:
        result["source_rejection_reasons"] = [
            "one or more source retrieval or schema operations failed; execution is ERROR"
        ]
        return result

    one_month = cboe_series["COR1M"]
    one_year = cboe_series["COR1Y"]
    live_union = set(one_month) | set(one_year)
    live_common = set(one_month) & set(one_year)
    latest_cboe = max(live_common) if live_common else None
    cboe_age = (retrieved_date - latest_cboe).days if latest_cboe else None
    aligned_fraction = len(live_common) / len(live_union) if live_union else 0.0

    target_dates = [day for day in target_rows if day >= LIVE_START]
    valid_target_dates = []
    valid_counts = []
    for day in target_dates:
        count = sum(value is not None for value in target_rows[day])
        valid_counts.append(count)
        if count >= MIN_VALID_PORTFOLIOS:
            valid_target_dates.append(day)
    target_coverage = (
        sum(count >= MIN_VALID_PORTFOLIOS for count in valid_counts) / len(valid_counts)
        if valid_counts else 0.0
    )
    latest_target = max(target_rows) if target_rows else None
    target_age = (retrieved_date - latest_target).days if latest_target else None
    common_dates = sorted(live_common & set(valid_target_dates))

    for symbol in ("COR1M", "COR1Y"):
        summary = files[symbol]["statistics"]
        summary["age_days_at_retrieval"] = (
            (retrieved_date - date.fromisoformat(summary["last_live_date"])).days
            if summary["last_live_date"] else None
        )

    feature_data_ok = all(
        files[symbol]["statistics"]["invalid_live_rows"] == 0
        and files[symbol]["statistics"]["invalid_unclassified_rows"] == 0
        and files[symbol]["statistics"]["duplicate_live_dates"] == 0
        and files[symbol]["statistics"]["first_live_date"] == LIVE_START.isoformat()
        and files[symbol]["statistics"]["live_observations"] >= MIN_LIVE_OBSERVATIONS
        and files[symbol]["statistics"]["age_days_at_retrieval"] is not None
        and files[symbol]["statistics"]["age_days_at_retrieval"] <= CBOE_MAX_AGE_DAYS
        for symbol in ("COR1M", "COR1Y")
    )
    feature_data_ok = feature_data_ok and aligned_fraction >= 0.99
    target_data_ok = (
        len(target_industries) == EXPECTED_PORTFOLIOS
        and target_coverage >= MIN_TARGET_COVERAGE
        and target_age is not None
        and target_age <= FRENCH_MAX_AGE_DAYS
    )
    overlap_ok = len(common_dates) >= MIN_OVERLAP_DATES

    result["feature_source_status"] = "PROVISIONAL_ACCEPTED" if feature_data_ok else "NOT_ACCEPTED"
    result["target_source_status"] = "PROVISIONAL_ACCEPTED" if target_data_ok else "NOT_ACCEPTED"
    result["acceptance_gates"].update({
        "cboe_public_files_retrieved_and_parsed": "PASS",
        "cboe_live_launch_date_and_history_coverage": "PASS" if feature_data_ok else "FAIL",
        "cboe_date_alignment": "PASS" if aligned_fraction >= 0.99 else "FAIL",
        "french_49_industry_schema_and_coverage": "PASS" if target_data_ok else "FAIL",
        "minimum_common_sample": "PASS" if overlap_ok else "FAIL",
        "historical_first_publication_time": "UNKNOWN",
        "historical_revision_policy": "UNKNOWN",
        "data_license_for_research_use": "REVIEW_REQUIRED",
        "target_universe_alignment": "PROXY_MISMATCH_REQUIRES_REVIEW",
    })
    result["coverage"] = {
        "cboe_cor1m_live_observations": len(one_month),
        "cboe_cor1y_live_observations": len(one_year),
        "cboe_common_live_observations": len(live_common),
        "cboe_date_alignment_fraction": aligned_fraction,
        "cboe_latest_common_date": latest_cboe.isoformat() if latest_cboe else None,
        "cboe_age_days": cboe_age,
        "french_industry_columns": len(target_industries),
        "french_industry_names": target_industries,
        "french_post_launch_dates": len(target_dates),
        "french_valid_dates_at_minimum_portfolio_count": len(valid_target_dates),
        "french_valid_coverage_fraction": target_coverage,
        "french_latest_date": latest_target.isoformat() if latest_target else None,
        "french_age_days": target_age,
        "common_eligible_dates": len(common_dates),
        "first_common_date": common_dates[0].isoformat() if common_dates else None,
        "last_common_date": common_dates[-1].isoformat() if common_dates else None,
    }
    result["source_rejection_reasons"] = [
        "Cboe public EOD history does not establish an archive-wide historical first-publication timestamp or revision/vintage policy.",
        "Cboe CDN accessibility does not itself establish the applicable research-use licence; Cboe DataShop/feed terms require review before admission.",
        "The Cboe implied-correlation basket is a dynamic top-50 constituent basket, while the proposed target is a 49-industry portfolio panel; the cross-universe proxy mismatch requires an explicit scientific justification.",
        "The French industry archive is current-vintage; no immutable historical revision ledger was established in this source-only screen.",
    ]
    if not feature_data_ok:
        result["source_rejection_reasons"].append("Cboe live-history coverage, freshness, schema quality or date alignment failed its frozen data checks.")
    if not target_data_ok:
        result["source_rejection_reasons"].append("French industry target schema, completeness or freshness failed its frozen data checks.")
    if not overlap_ok:
        result["source_rejection_reasons"].append("The common post-launch feature/target sample is below the frozen minimum.")
    result["next_action"] = (
        "Review official Cboe publication, revision and licensing terms and the top-50-versus-industry target mismatch; "
        "do not admit a model until both sources and the novelty case are accepted."
    )
    return result


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        result = run_preflight(
            args.source_sha,
            args.source_comment_id,
            args.source_control_pr,
            args.source_actor,
            args.run_id,
        )
    except Exception as exc:
        result = {
            "screen_id": SCREEN_ID,
            "candidate_hypothesis_id": "QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01",
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "feature_source_status": "NOT_ASSESSED",
            "target_source_status": "NOT_ASSESSED",
            "backtest_status": "NOT_RUN",
            "hypothesis_status": "NOT_ADMITTED",
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "run_id": str(args.run_id),
            "source_commit_sha": args.source_sha,
            "source_comment_id": args.source_comment_id,
            "source_control_pr": args.source_control_pr,
            "source_actor": args.source_actor,
            "errors": [{"error": f"{type(exc).__name__}: {exc}"}],
            "source_rejection_reasons": ["provenance validation or source execution failed"],
        }
    (output_dir / "preflight.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "feature_source_status": result.get("feature_source_status"),
        "target_source_status": result.get("target_source_status"),
        "coverage": result.get("coverage"),
        "errors": result.get("errors"),
        "source_rejection_reasons": result.get("source_rejection_reasons"),
    }, indent=2))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
