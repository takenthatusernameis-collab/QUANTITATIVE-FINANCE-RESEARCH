#!/usr/bin/env python3
"""Read-only, metadata-only FINRA Reg SHO daily short-volume source preflight."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import time
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

CANDIDATE_ID = "QFR-2026-12-02-FINRA-OFFEX-SHORT-VOLUME-DISPERSION-INDUSTRY-RV-01"
URL_TEMPLATE = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{yyyymmdd}.txt"
USER_AGENT = "QFR-public-research/1.0 (read-only FINRA source feasibility)"
TIMEOUT_SECONDS = 35
MAX_BYTES = 20_000_000
MIN_ROWS_PER_SAMPLE = 1000
SAMPLE_DATES = (
    "2019-01-02", "2019-12-31", "2020-01-02", "2021-01-04",
    "2022-01-03", "2024-01-02", "2026-11-30",
)
REQUIRED_COLUMNS = ("date", "symbol", "shortvolume", "shortexemptvolume", "totalvolume", "market")
ALLOWED_MARKET_CODES = {"N", "Q", "B", "D"}
TRANSIENT_HTTP = {429, 500, 502, 503, 504}


def build_url(trade_date: str) -> str:
    parsed = datetime.strptime(trade_date, "%Y-%m-%d")
    return URL_TEMPLATE.format(yyyymmdd=parsed.strftime("%Y%m%d"))


def fetch_bytes(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    for attempt in range(2):
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/plain,*/*"})
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise RuntimeError(f"response exceeded {MAX_BYTES} bytes")
                return {"status": response.status, "body": body, "url": response.geturl(),
                        "headers": dict(response.headers.items())}
        except HTTPError as exc:
            if exc.code in TRANSIENT_HTTP and attempt == 0:
                time.sleep(1)
                continue
            if exc.code in (403, 404):
                return {"status": exc.code, "body": b"", "url": url,
                        "headers": dict(exc.headers.items()) if exc.headers else {},
                        "error": f"HTTP {exc.code}"}
            raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def _decimal(raw: str, field: str) -> Decimal:
    value = Decimal(str(raw).strip())
    if not value.is_finite() or value < 0:
        raise ValueError(f"{field} must be finite and non-negative")
    return value


def parse_file(body: bytes, expected_date: str) -> dict:
    """Parse FINRA's pipe-delimited file and validate its documented record-count trailer."""
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")), delimiter="|")
    if not reader.fieldnames:
        raise ValueError("missing header row")
    normalized = {str(name).strip().lower(): name for name in reader.fieldnames}
    missing = [field for field in REQUIRED_COLUMNS if field not in normalized]
    if missing:
        raise ValueError(f"missing required columns: {missing}")
    row_count = data_record_count = invalid_rows = date_mismatch_rows = duplicate_keys = 0
    hierarchy_violations = zero_total_rows = 0
    blank_symbol_rows = non_security_rows = symbol_missing_with_data_rows = 0
    trailer_rows = trailer_count = 0
    symbols, seen = set(), set()
    markets = Counter()
    for row in reader:
        if not row or not any(value not in (None, "") for value in row.values()):
            continue
        row_count += 1
        values = {key: row.get(column, "") for key, column in normalized.items()}
        day = str(values.get("date") or "").strip()
        symbol = str(values.get("symbol") or "").strip()
        short_raw = str(values.get("shortvolume") or "").strip()
        exempt_raw = str(values.get("shortexemptvolume") or "").strip()
        total_raw = str(values.get("totalvolume") or "").strip()
        market_raw = str(values.get("market") or "").strip()
        has_trade_fields = any((short_raw, exempt_raw, total_raw, market_raw))
        if not symbol and not has_trade_fields:
            blank_symbol_rows += 1
            if day.isdigit() and len(day) != 8:
                trailer_rows += 1
                trailer_count = int(day)
            else:
                non_security_rows += 1
                invalid_rows += 1
            continue
        if not symbol:
            blank_symbol_rows += 1
            symbol_missing_with_data_rows += 1
            invalid_rows += 1
            continue
        data_record_count += 1
        if day != expected_date.replace("-", "") and day != expected_date:
            date_mismatch_rows += 1
            invalid_rows += 1
            continue
        key = (day, symbol)
        if key in seen:
            duplicate_keys += 1
        seen.add(key)
        try:
            short = _decimal(short_raw, "ShortVolume")
            exempt = _decimal(exempt_raw, "ShortExemptVolume")
            total = _decimal(total_raw, "TotalVolume")
        except (InvalidOperation, ValueError, TypeError):
            invalid_rows += 1
            continue
        if total == 0:
            zero_total_rows += 1
        if exempt > short or short > total:
            hierarchy_violations += 1
        market_tokens = [token.strip().upper() for token in market_raw.split(",") if token.strip()]
        if not market_tokens:
            invalid_rows += 1
        for token in market_tokens:
            markets[token] += 1
        symbols.add(symbol)
    trailer_count_matches = trailer_rows == 1 and trailer_count == data_record_count
    return {
        "row_count": row_count,
        "data_record_count": data_record_count,
        "distinct_symbols": len(symbols),
        "invalid_rows": invalid_rows,
        "date_mismatch_rows": date_mismatch_rows,
        "blank_symbol_rows": blank_symbol_rows,
        "non_security_rows": non_security_rows,
        "symbol_missing_with_data_rows": symbol_missing_with_data_rows,
        "trailer_rows": trailer_rows,
        "trailer_count": trailer_count if trailer_rows == 1 else None,
        "trailer_count_matches_data_rows": trailer_count_matches,
        "duplicate_date_symbol_keys": duplicate_keys,
        "volume_hierarchy_violations": hierarchy_violations,
        "zero_total_volume_rows": zero_total_rows,
        "market_code_row_counts": dict(sorted(markets.items())),
        "unknown_market_codes": sorted(set(markets) - ALLOWED_MARKET_CODES),
        "schema_valid": True,
    }

def _sample_metadata(trade_date: str, response: dict) -> dict:
    body = response.get("body", b"")
    headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
    item = {
        "trade_date": trade_date, "url": response.get("url"),
        "http_status": response.get("status"), "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest() if body else None,
        "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"), "etag": headers.get("etag"),
    }
    if response.get("status") != 200:
        item["availability_error"] = response.get("error", f"HTTP {response.get('status')}")
        item["schema_valid"] = False
        return item
    parsed = parse_file(body, trade_date)
    item.update(parsed)
    item["rows_gate"] = parsed["data_record_count"] >= MIN_ROWS_PER_SAMPLE
    item["row_quality_gate"] = (
        parsed["invalid_rows"] == 0 and parsed["duplicate_date_symbol_keys"] == 0
        and parsed["volume_hierarchy_violations"] == 0 and parsed["unknown_market_codes"] == []
        and parsed["trailer_count_matches_data_rows"] is True
    )
    return item


def run_preflight(source_sha: str, run_id: str, source_comment_id: str,
                  source_control_pr: str, source_actor: str, fetcher=fetch_bytes,
                  sample_dates: tuple[str, ...] = SAMPLE_DATES) -> dict:
    started = datetime.now(timezone.utc)
    samples, execution_errors = [], []
    for trade_date in sample_dates:
        url = build_url(trade_date)
        try:
            samples.append(_sample_metadata(trade_date, fetcher(url)))
        except Exception as exc:
            execution_errors.append({"trade_date": trade_date, "error": f"{type(exc).__name__}: {exc}"})
            samples.append({"trade_date": trade_date, "url": url, "http_status": None,
                            "schema_valid": False, "execution_error": execution_errors[-1]["error"]})
    historical = [item for item in samples if item["trade_date"] != sample_dates[-1]]
    all_available = len(samples) == len(sample_dates) and all(item.get("http_status") == 200 for item in samples)
    all_schema = all(item.get("schema_valid") is True for item in samples)
    all_rows = all(item.get("rows_gate") is True for item in samples)
    all_quality = all(item.get("row_quality_gate") is True for item in samples)
    historical_available = bool(historical) and all(item.get("http_status") == 200 for item in historical)
    return {
        "candidate_id": CANDIDATE_ID,
        "execution_status": "ERROR" if execution_errors else "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "evidence_tier": "INCONCLUSIVE",
        "hypothesis_status": "IDEA_NOT_ADMITTED",
        "model_status": "NOT_RUN",
        "backtest_status": "NOT_RUN",
        "source_sha": source_sha, "run_id": str(run_id),
        "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr), "source_actor": source_actor,
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "finished_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "requested_sample_dates": list(sample_dates), "sample_count": len(samples),
        "successful_sample_count": sum(item.get("http_status") == 200 for item in samples),
        "historical_sample_count": len(historical),
        "historical_success_count": sum(item.get("http_status") == 200 for item in historical),
        "samples": samples,
        "technical_gates": {
            "all_representative_dates_available": all_available,
            "all_files_have_expected_schema": all_schema,
            "minimum_rows_each_file": all_rows,
            "no_invalid_duplicate_or_hierarchy_rows": all_quality,
            "all_record_count_trailers_match": all(item.get("trailer_count_matches_data_rows") is True for item in samples),
            "historical_samples_available": historical_available,
        },
        "execution_errors": execution_errors,
        "source_semantics": {
            "short_volume": "aggregate reported share volume of executed short-sale and short-sale-exempt trades during regular trading hours, reported to FINRA trade reporting facilities",
            "short_exempt_volume": "subset aggregate of reported short-sale-exempt execution volume",
            "total_volume": "aggregate reported share volume of all executed regular-session trades in the relevant FINRA-reported daily files",
            "market_codes": {"N": "NYSE TRF", "Q": "NASDAQ TRF Carteret", "B": "NASDAQ TRF Chicago", "D": "ADF"},
            "not_short_interest": True, "not_exchange_wide_consolidated_volume": True,
        },
        "access_and_evidence_limits": [
            "The documented FINRA Reg SHO Daily Short Sale Volume API is rolling 12-month data only; it does not establish historical CDN archive coverage.",
            "The historical daily CDN URL pattern is tested as a separate public-file route; sample success does not establish complete archive coverage.",
            "First-publication timestamps and file revision/correction policy have not been established.",
            "FINRA data-use and copyright terms require a separate documented research-use review before model implementation or redistribution.",
            "The series covers short-sale executions reported to FINRA trade reporting facilities, not exchange-executed short volume or all consolidated equity trading.",
            "Short-sale execution volume is not short interest, a net short position, or evidence by itself of directional bearish pressure.",
            "NMS-stock files dated on or after 2026-02-23 may carry six-decimal fractional-share quantities; validation uses Decimal.",
        ],
        "disposition_reasons": [
            "Source acceptance remains NOT_ACCEPTED until historical archive coverage, first-publication/revision policy, availability timing and data-use terms are verified.",
            "No target-series acceptance or literature novelty decision is claimed.",
            "No model, backtest, holdout inspection, PnL calculation, ranking or trading decision was performed.",
        ],
        "raw_source_persisted": False, "raw_security_level_values_persisted": False,
    }


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        result = run_preflight(args.source_sha, args.run_id, args.source_comment_id,
                               args.source_control_pr, args.source_actor)
    except Exception as exc:
        result = {
            "candidate_id": CANDIDATE_ID, "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED", "hypothesis_status": "IDEA_NOT_ADMITTED",
            "model_status": "NOT_RUN", "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
