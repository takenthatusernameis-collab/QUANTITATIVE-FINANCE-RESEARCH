#!/usr/bin/env python3
"""Read-only structural preflight for New York Fed Tri-Party/GCF Repo workbooks.

This screen verifies download integrity and exposes workbook structure. It does
not accept the data for research, infer first-release status, or claim a
revision-history contract.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import urllib.request
from urllib.parse import urlparse
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


SOURCE_SCREEN_ID = "QFR-2026-11-29-TRIPARTY-REPO-HAIRCUT-SOURCE-SCREEN-01"
MAX_FILE_BYTES = 50 * 1024 * 1024
REQUEST_TIMEOUT_SECONDS = 30
MAX_ROWS_TO_SCAN = 100_000
MAX_SAMPLE_ROWS = 4
MAX_SAMPLE_COLUMNS = 12

SOURCE_FILES = {
    "pre_nov_2025": (
        "https://www.newyorkfed.org/medialibrary/Research/Interactives/Data/"
        "tri-party-repo/tri-party-repo-preNov25_data"
    ),
    "post_nov_2025": (
        "https://www.newyorkfed.org/medialibrary/Research/Interactives/Data/"
        "tri-party-repo/tri-party-repo_data"
    ),
}

DATE_HEADER_TOKENS = ("date", "as of", "asof", "snapshot", "period", "month")
HEADER_TOKENS = (
    "date", "asset", "collateral", "haircut", "margin", "volume",
    "concentration", "repo", "gcf", "percentile", "median",
)


def _stringify(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if not candidate:
        return None
    for fmt in (
        "%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y",
        "%Y%m%d", "%b %Y", "%B %Y", "%b-%y", "%B-%Y",
    ):
        try:
            parsed = datetime.strptime(candidate, fmt)
            return parsed.date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(candidate.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _header_score(values: tuple[Any, ...]) -> int:
    text_values = [str(v).strip().lower() for v in values if isinstance(v, str) and v.strip()]
    if len(text_values) < 2:
        return -1
    keyword_hits = sum(any(token in value for token in HEADER_TOKENS) for value in text_values)
    return len(text_values) + 3 * keyword_hits


def inspect_sheet(ws: Any) -> dict[str, Any]:
    max_row = int(ws.max_row or 0)
    max_column = int(ws.max_column or 0)
    scan_end = min(max_row, MAX_ROWS_TO_SCAN)
    if max_row == 0 or max_column == 0:
        return {
            "sheet_name": ws.title, "sheet_state": getattr(ws, "sheet_state", "visible"),
            "max_row": max_row, "max_column": max_column, "nonempty_cell_count": 0,
            "rows_scanned": 0, "scan_truncated": False, "candidate_header_row": None,
            "candidate_headers": [], "date_columns_zero_based": [], "date_count": 0,
            "unique_date_count": 0, "duplicate_date_count": 0, "first_date": None,
            "latest_date": None, "sample_rows": [],
        }

    best_row = None
    best_score = -1
    for row_number, values in enumerate(
        ws.iter_rows(min_row=1, max_row=min(max_row, 30), values_only=True), start=1
    ):
        score = _header_score(tuple(values))
        if score > best_score:
            best_row, best_score = row_number, score

    header_values: tuple[Any, ...] = ()
    if best_row is not None:
        header_values = tuple(
            next(ws.iter_rows(min_row=best_row, max_row=best_row, values_only=True))
        )
    headers = [
        str(value).strip() if value is not None else ""
        for value in header_values[:MAX_SAMPLE_COLUMNS]
    ]

    date_columns = [
        index for index, value in enumerate(headers)
        if value and any(token in value.lower() for token in DATE_HEADER_TOKENS)
    ]

    # If headers are merged, abbreviated, or absent, identify columns only
    # when multiple sampled cells parse unambiguously as dates.
    if not date_columns:
        sample_end = min(scan_end, (best_row or 0) + 50)
        for column_index in range(max_column):
            parsed_count = 0
            for values in ws.iter_rows(
                min_row=(best_row or 0) + 1,
                max_row=sample_end,
                min_col=column_index + 1,
                max_col=column_index + 1,
                values_only=True,
            ):
                if values and parse_date(values[0]) is not None:
                    parsed_count += 1
            if parsed_count >= 2:
                date_columns.append(column_index)

    date_values: list[date] = []
    nonempty_cell_count = 0
    for row_number, values in enumerate(
        ws.iter_rows(min_row=1, max_row=scan_end, values_only=True), start=1
    ):
        nonempty_cell_count += sum(
            value is not None and (not isinstance(value, str) or bool(value.strip()))
            for value in values
        )
        if row_number <= (best_row or 0):
            continue
        for column_index in date_columns:
            if column_index < len(values):
                parsed = parse_date(values[column_index])
                if parsed is not None:
                    date_values.append(parsed)
                    break

    unique_dates = sorted(set(date_values))
    duplicate_date_count = len(date_values) - len(unique_dates)

    sample_rows = []
    sample_start = (best_row or 0) + 1
    for values in ws.iter_rows(
        min_row=max(1, sample_start),
        max_row=min(scan_end, sample_start + MAX_SAMPLE_ROWS - 1),
        max_col=min(max_column, MAX_SAMPLE_COLUMNS),
        values_only=True,
    ):
        if any(value is not None for value in values):
            sample_rows.append([_stringify(value) for value in values])

    return {
        "sheet_name": ws.title,
        "sheet_state": getattr(ws, "sheet_state", "visible"),
        "max_row": max_row,
        "max_column": max_column,
        "nonempty_cell_count": nonempty_cell_count,
        "rows_scanned": scan_end,
        "scan_truncated": max_row > MAX_ROWS_TO_SCAN,
        "candidate_header_row": best_row,
        "candidate_headers": headers,
        "date_columns_zero_based": date_columns,
        "date_count": len(date_values),
        "unique_date_count": len(unique_dates),
        "duplicate_date_count": duplicate_date_count,
        "first_date": unique_dates[0].isoformat() if unique_dates else None,
        "latest_date": unique_dates[-1].isoformat() if unique_dates else None,
        "sample_rows": sample_rows,
    }


def inspect_workbook(raw: bytes) -> dict[str, Any]:
    if not raw:
        raise ValueError("empty workbook body")
    if not raw.startswith(b"PK\x03\x04"):
        raise ValueError("response body is not an XLSX/ZIP workbook")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("openpyxl is required for the task-specific workbook preflight") from exc
    workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        properties = workbook.properties
        sheets = [inspect_sheet(sheet) for sheet in workbook.worksheets]
        if not sheets:
            raise ValueError("workbook contains no worksheets")
        if not any(sheet["nonempty_cell_count"] > 0 for sheet in sheets):
            raise ValueError("workbook contains no non-empty worksheets")
        return {
            "created": _stringify(properties.created),
            "modified": _stringify(properties.modified),
            "creator": properties.creator,
            "last_modified_by": properties.lastModifiedBy,
            "title": properties.title,
            "sheet_count": len(sheets),
            "sheets": sheets,
        }
    finally:
        workbook.close()


def download_workbook(url: str) -> tuple[bytes, dict[str, Any]]:
    request_started = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QFR-research-source-preflight/1.0",
            "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, application/octet-stream, */*",
        },
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        status = int(response.status)
        headers = response.headers
        if status != 200:
            raise RuntimeError(f"unexpected HTTP status {status}")
        final_url = response.geturl()
        parsed_url = urlparse(final_url)
        if parsed_url.scheme != "https" or parsed_url.hostname not in {"www.newyorkfed.org", "newyorkfed.org"}:
            raise ValueError(f"unexpected final download host: {parsed_url.hostname}")
        content_length = headers.get("Content-Length")
        if content_length and int(content_length) > MAX_FILE_BYTES:
            raise ValueError(f"Content-Length exceeds {MAX_FILE_BYTES} byte cap")
        raw = response.read(MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES:
            raise ValueError(f"download exceeds {MAX_FILE_BYTES} byte cap")
        if not raw.startswith(b"PK\x03\x04"):
            raise ValueError("download is not an XLSX/ZIP body")
        metadata = {
            "http_status": status,
            "content_type": headers.get("Content-Type"),
            "content_length_header": content_length,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "etag": headers.get("ETag"),
            "last_modified": headers.get("Last-Modified"),
            "final_url": final_url,
            "request_started_at_utc": request_started,
            "request_completed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        return raw, metadata


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str = "",
    source_control_pr: str = "",
    source_actor: str = "",
) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("source SHA must be a 40-character lowercase hexadecimal commit ID")
    files: dict[str, Any] = {}
    for label, url in SOURCE_FILES.items():
        raw, response_metadata = download_workbook(url)
        workbook_metadata = inspect_workbook(raw)
        files[label] = {
            "requested_url": url,
            **response_metadata,
            "workbook": workbook_metadata,
        }

    return {
        "schema_version": 1,
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "workflow_run_id": str(run_id),
        "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr),
        "source_actor": str(source_actor),
        "source_commit_sha": source_sha,
        "execution_status": "COMPLETED",
        "technical_preflight_status": "PASSED",
        "source_acceptance": "NOT_ACCEPTED",
        "acceptance_reason": (
            "This bounded screen verifies XLSX integrity and exposes workbook structure only. "
            "Field semantics, comparable pre/post-November-2025 definitions, publication-time "
            "alignment, historical revisions/vintages, and the proposed predictor/target "
            "construction still require independent review."
        ),
        "official_source_policy": {
            "snapshot_date": "seventh business day of the month, or an alternate typical day",
            "publication": "on or after the eleventh day of the month, with stated exceptions",
            "historical_coverage_claim": "published monthly since May 2010",
            "vintage_status": "NOT_ESTABLISHED",
            "revision_policy": "NOT_ESTABLISHED",
            "coverage_limit": (
                "U.S. tri-party repo transactions on clearing-bank platforms; excludes bilateral repo"
            ),
            "known_reporting_break": (
                "November 2025: Federal Reserve and Sponsored GC trades filtered out; "
                "alternative financing filtered out; average tri-party repo volume no longer "
                "reported in the pre-Nov2025 daily_average series"
            ),
        },
        "files": files,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", default="triparty-repo-source-preflight.json")
    args = parser.parse_args()

    try:
        manifest = run_preflight(
            args.source_sha, args.run_id, args.source_comment_id,
            args.source_control_pr, args.source_actor
        )
        Path(args.output).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(manifest, indent=2, sort_keys=True))
        print(f"TRIPARTY_SOURCE_PREFLIGHT={manifest['technical_preflight_status']}")
        print(f"SOURCE_ACCEPTANCE={manifest['source_acceptance']}")
        return 0
    except Exception as exc:
        error_manifest = {
            "schema_version": 1,
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "workflow_run_id": str(args.run_id),
            "source_comment_id": str(args.source_comment_id),
            "source_control_pr": str(args.source_control_pr),
            "source_actor": str(args.source_actor),
            "source_commit_sha": args.source_sha,
            "execution_status": "ERROR",
            "technical_preflight_status": "FAILED",
            "source_acceptance": "NOT_ACCEPTED",
            "error_type": type(exc).__name__,
            "error": str(exc),
        }
        Path(args.output).write_text(json.dumps(error_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(error_manifest, indent=2, sort_keys=True))
        raise


if __name__ == "__main__":
    raise SystemExit(main())
