#!/usr/bin/env python3
"""Bounded monthly/transition-sampled audit of Treasury's dated DTS PDF archive.

This is source-feasibility work only. A sampled PDF archive cannot establish
first-release status or a complete revision history, so source acceptance is
intentionally never promoted by this program.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import treasury_tga_source_preflight as base

ANCHOR_DATES = (
    "2005-10-03",
    "2013-10-18",
    "2015-11-03",
    "2018-02-12",
    "2019-08-05",
    "2021-09-30",
    "2021-10-01",
    "2022-04-14",
    "2022-04-18",
    "2024-04-09",
    "2026-11-25",
)
MAX_PDF_BYTES = 20_000_000
PDF_TIMEOUT_SECONDS = 25
PDF_WORKERS = 6
PDF_RETRIES = 2
POST_SCHEMA_CUTOFF = date(2022, 4, 18)


def select_sample_dates(
    statement_dates: list[str], anchor_dates: tuple[str, ...] = ANCHOR_DATES
) -> list[dict]:
    """Select the lower-median available statement date in every month plus anchors."""
    if not statement_dates:
        raise ValueError("statement-date inventory is empty")
    if len(set(statement_dates)) != len(statement_dates):
        raise ValueError("statement-date inventory contains duplicate dates")
    normalized = sorted(statement_dates)
    for day in normalized:
        date.fromisoformat(day)

    missing_anchors = sorted(set(anchor_dates) - set(normalized))
    if missing_anchors:
        raise ValueError(f"required historical anchors absent from API inventory: {missing_anchors}")

    by_month: dict[str, list[str]] = {}
    for day in normalized:
        by_month.setdefault(day[:7], []).append(day)

    reasons: dict[str, set[str]] = {}
    for _, days in sorted(by_month.items()):
        selected = days[(len(days) - 1) // 2]
        reasons.setdefault(selected, set()).add("monthly_lower_median")
    for day in anchor_dates:
        reasons.setdefault(day, set()).add("historical_anchor")

    return [
        {"statement_date": day, "selection_reasons": sorted(reasons[day])}
        for day in sorted(reasons)
    ]


def fetch_all_api_rows(endpoint: str, tag: str, source_dir: Path) -> dict:
    """Fetch every page with stable pagination metadata and exact row-count checks."""
    params = {
        "sort": "record_date,src_line_nbr",
        "page[size]": 1000,
        "page[number]": 1,
    }
    status, raw, url, content_type = base.request_bytes(
        endpoint, params, timeout_seconds=30
    )
    if status != 200:
        raise RuntimeError(f"{tag} API returned HTTP {status}: {url}")
    payload = base.read_payload(raw, url)
    total_count, total_pages = base.page_metadata(payload)
    if total_pages > base.MAX_PAGES:
        raise RuntimeError(f"{tag} API pagination exceeds bound: {total_pages} pages")

    rows: list[dict] = []
    page_counts: list[int] = []
    digest = hashlib.sha256()
    api_dir = source_dir / "api"
    api_dir.mkdir(parents=True, exist_ok=True)

    for page in range(1, total_pages + 1):
        if page == 1:
            page_raw, page_url, page_payload = raw, url, payload
        else:
            status, page_raw, page_url, _ = base.request_bytes(
                endpoint, dict(params, **{"page[number]": page}), timeout_seconds=30
            )
            if status != 200:
                raise RuntimeError(f"{tag} API page {page} returned HTTP {status}: {page_url}")
            page_payload = base.read_payload(page_raw, page_url)
            page_count, page_total = base.page_metadata(page_payload)
            if (page_count, page_total) != (total_count, total_pages):
                raise RuntimeError(f"{tag} API pagination metadata changed on page {page}")

        batch = page_payload["data"]
        if not isinstance(batch, list):
            raise RuntimeError(f"{tag} API page {page} data is not a list")
        rows.extend(batch)
        page_counts.append(len(batch))
        digest.update(page_raw)
        (api_dir / f"{tag}_page_{page}.json").write_bytes(page_raw)

    if len(rows) != total_count:
        raise RuntimeError(
            f"{tag} API pagination incomplete: expected {total_count}, retrieved {len(rows)}"
        )
    duplicate_count = len(rows) - len({base.fingerprint(row) for row in rows})
    return {
        "rows": rows,
        "row_count": len(rows),
        "total_count": total_count,
        "total_pages": total_pages,
        "page_row_counts": page_counts,
        "duplicate_rows": duplicate_count,
        "sha256": digest.hexdigest(),
        "content_type": content_type,
    }


def iso_value(value) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except (TypeError, ValueError):
            pass
    return str(value)


def normalize_pdf_metadata(metadata) -> dict:
    """Read embedded PDF metadata without treating it as proof of publication."""
    if metadata is None:
        return {
            "creation_date": None,
            "modification_date": None,
            "creator": None,
            "producer": None,
        }

    def get_value(raw_key: str, attribute: str):
        try:
            value = getattr(metadata, attribute, None)
        except Exception:
            value = None
        if value is None and hasattr(metadata, "get"):
            try:
                value = metadata.get(raw_key)
            except Exception:
                value = None
        return iso_value(value)

    return {
        "creation_date": get_value("/CreationDate", "creation_date"),
        "modification_date": get_value("/ModDate", "modification_date"),
        "creator": get_value("/Creator", "creator"),
        "producer": get_value("/Producer", "producer"),
    }


def etag_matches_md5(etag: str | None, body: bytes) -> bool | None:
    if not etag:
        return None
    candidate = etag.strip()
    if candidate.startswith("W/"):
        return None
    candidate = candidate.strip('"')
    if not re.fullmatch(r"[0-9a-fA-F]{32}", candidate):
        return None
    return hashlib.md5(body).hexdigest().lower() == candidate.lower()


def fetch_pdf_document(day: str, source_dir: Path) -> dict:
    """Download one bounded official PDF and preserve headers, hash and parsed content."""
    url = base.PDF_BASE + day.replace("-", "") + ".pdf"
    headers = {
        "User-Agent": "QFR-public-research/1.0",
        "Accept": "application/pdf,*/*",
    }
    response = None
    last_error = None

    for attempt in range(PDF_RETRIES + 1):
        request = Request(url, headers=headers)
        try:
            response = urlopen(request, timeout=PDF_TIMEOUT_SECONDS)
            break
        except HTTPError as exc:
            if exc.code == 404:
                return {
                    "requested_statement_date": day,
                    "url": url,
                    "available": False,
                    "http_status": 404,
                    "content_type": exc.headers.get("Content-Type", ""),
                    "last_modified": exc.headers.get("Last-Modified"),
                    "etag": exc.headers.get("ETag"),
                    "error": None,
                }
            last_error = f"HTTP {exc.code}: {exc}"
            retryable = exc.code in base.RETRY_STATUSES
            exc.close()
            if not retryable or attempt == PDF_RETRIES:
                break
        except (URLError, TimeoutError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt == PDF_RETRIES:
                break
        time.sleep(min(2 ** attempt, 4))

    if response is None:
        return {
            "requested_statement_date": day,
            "url": url,
            "available": False,
            "http_status": None,
            "error": last_error or "request failed without a response",
            "fatal_transport_error": True,
        }

    with response:
        status = response.status
        response_headers = response.headers
        body = response.read(MAX_PDF_BYTES + 1)

    content_type = response_headers.get("Content-Type", "")
    etag = response_headers.get("ETag")
    last_modified = response_headers.get("Last-Modified")
    content_length = response_headers.get("Content-Length")
    if len(body) > MAX_PDF_BYTES:
        return {
            "requested_statement_date": day,
            "url": url,
            "available": False,
            "http_status": status,
            "error": f"PDF exceeded {MAX_PDF_BYTES}-byte bound",
            "fatal_processing_error": True,
        }
    if status != 200:
        return {
            "requested_statement_date": day,
            "url": url,
            "available": False,
            "http_status": status,
            "content_type": content_type,
            "last_modified": last_modified,
            "etag": etag,
            "error": f"unexpected HTTP status {status}",
            "fatal_transport_error": True,
        }
    if not body.startswith(b"%PDF-"):
        return {
            "requested_statement_date": day,
            "url": url,
            "available": False,
            "http_status": status,
            "content_type": content_type,
            "last_modified": last_modified,
            "etag": etag,
            "error": "HTTP 200 response does not contain a PDF signature",
        }

    pdf_dir = source_dir / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    (pdf_dir / f"DailyTreasuryStatement_{day.replace('-', '')}.pdf").write_bytes(body)

    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(body))
        extracted_text = "\n".join(
            page.extract_text(extraction_mode="layout") or "" for page in reader.pages
        )
        parsed = base.parse_pdf_text(extracted_text)
        metadata = normalize_pdf_metadata(reader.metadata)
    except Exception as exc:
        return {
            "requested_statement_date": day,
            "url": url,
            "available": True,
            "http_status": status,
            "error": f"{type(exc).__name__}: {exc}",
            "fatal_processing_error": True,
            "sha256": hashlib.sha256(body).hexdigest(),
        }

    try:
        creation_date = (
            date.fromisoformat(metadata["creation_date"][:10])
            if metadata["creation_date"]
            else None
        )
        creation_delta_days = (
            (creation_date - date.fromisoformat(day)).days if creation_date else None
        )
    except ValueError:
        creation_delta_days = None

    try:
        reported_content_length = int(content_length) if content_length else None
    except (TypeError, ValueError):
        reported_content_length = None

    return {
        "requested_statement_date": day,
        "url": url,
        "available": True,
        "http_status": status,
        "content_type": content_type,
        "content_type_is_pdf": "pdf" in content_type.lower(),
        "content_length_header_bytes": reported_content_length,
        "content_length_matches_body": (
            len(body) == reported_content_length if reported_content_length is not None else None
        ),
        "body_size_bytes": len(body),
        "last_modified": last_modified,
        "etag": etag,
        "etag_matches_body_md5": etag_matches_md5(etag, body),
        "sha256": hashlib.sha256(body).hexdigest(),
        **metadata,
        "creation_date_calendar_days_after_statement": creation_delta_days,
        "statement_date": parsed["statement_date"],
        "statement_date_matches_requested_filename": parsed["statement_date"] == day,
        "following_business_day_4pm_footnote_present": parsed[
            "following_business_day_4pm_footnote_present"
        ],
        "table_i_values_usd_millions": parsed["table_i_values_usd_millions"],
        "table_i_balance_values_complete": parsed["table_i_balance_values_complete"],
        "table_i_flow_values_complete": parsed["table_i_flow_values_complete"],
        "table_ii_present": parsed["table_ii_present"],
        "text_length": parsed["text_length"],
        "error": None,
    }


def compare_pdf_to_api(pdf: dict, api_summary: dict | None) -> dict:
    if not api_summary:
        return {"comparable": False, "reason": "matching API balance summary missing"}
    values = pdf.get("table_i_values_usd_millions") or {}
    if not pdf.get("table_i_balance_values_complete"):
        return {"comparable": False, "reason": "PDF Table I balances incomplete"}

    differences = {
        "opening_usd_millions": (
            values["opening_usd_millions"] - api_summary["opening_usd_millions"]
        ),
        "closing_usd_millions": (
            values["closing_usd_millions"] - api_summary["closing_usd_millions"]
        ),
    }
    for kind in ("deposits", "withdrawals"):
        pdf_value = values.get(f"{kind}_usd_millions")
        api_value = api_summary.get(f"table_i_{kind}_usd_millions")
        if pdf_value is not None and api_value is not None:
            differences[f"{kind}_usd_millions"] = pdf_value - api_value

    return {
        "comparable": True,
        "pdf_minus_api_usd_millions": differences,
        "all_values_within_1m": all(abs(value) <= 1.0 for value in differences.values()),
    }


def evaluate_pilot_records(records: list[dict]) -> dict:
    if not records:
        return {"passed": False, "failed_sample_count": 0, "failures": ["empty_sample"]}

    failures = []
    for record in records:
        day = record.get("requested_statement_date", "unknown")
        if not record.get("available"):
            failures.append(f"{day}:pdf_unavailable")
            continue
        if not record.get("content_type_is_pdf"):
            failures.append(f"{day}:content_type_not_pdf")
        if record.get("content_length_matches_body") is False:
            failures.append(f"{day}:content_length_mismatch")
        if not record.get("statement_date_matches_requested_filename"):
            failures.append(f"{day}:statement_date_mismatch")
        if not record.get("table_i_balance_values_complete"):
            failures.append(f"{day}:table_i_balance_incomplete")
        if not record.get("table_ii_present"):
            failures.append(f"{day}:table_ii_missing")
        if not record.get("following_business_day_4pm_footnote_present"):
            failures.append(f"{day}:publication_footnote_missing")
        comparison = record.get("pdf_api_comparison", {})
        if not comparison.get("comparable") or not comparison.get("all_values_within_1m"):
            failures.append(f"{day}:pdf_api_balance_mismatch_or_incomplete")
        reconciliation = record.get("api_table_i_table_ii_reconciliation", {})
        if not reconciliation.get("reconciles"):
            failures.append(f"{day}:api_table_i_table_ii_reconciliation_failed")
        if date.fromisoformat(day) >= POST_SCHEMA_CUTOFF:
            if not record.get("table_i_flow_values_complete"):
                failures.append(f"{day}:post_2022_table_i_flow_values_incomplete")
    return {
        "passed": not failures,
        "failed_sample_count": len({item.split(":", 1)[0] for item in failures}),
        "failures": failures,
    }




def summarize_sampled_detail_windows(windows: dict[str, dict], rows: list[dict]) -> dict:
    """Summarize bounded one-date Table II API windows without a full 492-page crawl."""
    duplicate_rows = len(rows) - len({base.fingerprint(row) for row in rows})
    digest_input = "\n".join(
        f"{day}:{windows[day].get('sha256', '')}"
        for day in sorted(windows)
    ) + "\n"
    return {
        "requested_dates": len(windows),
        "dates_with_rows": sum(int(item.get("row_count", 0)) > 0 for item in windows.values()),
        "dates_without_rows": sorted(
            day for day, item in windows.items() if int(item.get("row_count", 0)) == 0
        ),
        "row_count": len(rows),
        "page_count": sum(int(item.get("total_pages", 0)) for item in windows.values()),
        "duplicate_rows": duplicate_rows,
        "sha256": hashlib.sha256(digest_input.encode()).hexdigest(),
        "per_date": windows,
    }


def fetch_sampled_detail_windows(sample_plan: list[dict], source_dir: Path) -> tuple[list[dict], dict, list[str]]:
    """Fetch Table II rows only for sampled statement dates, with bounded concurrency."""
    detail_dir = source_dir / "sampled_detail_api"
    rows: list[dict] = []
    windows: dict[str, dict] = {}
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=PDF_WORKERS) as executor:
        futures = {
            executor.submit(
                base.fetch_window,
                base.DW,
                item["statement_date"],
                item["statement_date"],
                1000,
                detail_dir,
                "dw_" + item["statement_date"].replace("-", ""),
            ): item["statement_date"]
            for item in sample_plan
        }
        for future in as_completed(futures):
            day = futures[future]
            try:
                result = future.result()
                windows[day] = {
                    key: value for key, value in result.items() if key != "rows"
                }
                rows.extend(result["rows"])
                if result.get("duplicate_rows", 0):
                    errors.append(f"{day}: duplicate rows in sampled Table II API window")
            except Exception as exc:
                errors.append(f"{day}: {type(exc).__name__}: {exc}")
                windows[day] = {
                    "row_count": 0,
                    "total_pages": 0,
                    "sha256": "",
                    "error": f"{type(exc).__name__}: {exc}",
                }

    windows = dict(sorted(windows.items()))
    summary = summarize_sampled_detail_windows(windows, rows)
    if summary["duplicate_rows"]:
        errors.append("duplicate rows across sampled Table II API windows")
    return rows, summary, errors


def run_pilot(source_dir: Path) -> dict:
    started = time.monotonic()
    ocb = fetch_all_api_rows(base.OCB, "ocb", source_dir)

    statement_dates, date_duplicates = base.collect_statement_dates(ocb["rows"])
    if date_duplicates or ocb["duplicate_rows"]:
        raise RuntimeError(
            "Operating Cash Balance full-history duplicate rows detected: "
            f"statement_date_duplicates={date_duplicates}, ocb_rows={ocb['duplicate_rows']}"
        )
    sample_plan = select_sample_dates(statement_dates)

    balance_info = base.inspect_balance_rows(ocb["rows"])
    summaries = {row["record_date"]: row for row in balance_info["summaries"]}
    selected_summaries = [
        summaries[item["statement_date"]]
        for item in sample_plan
        if item["statement_date"] in summaries
    ]
    if len(selected_summaries) != len(sample_plan):
        missing = sorted(
            item["statement_date"] for item in sample_plan
            if item["statement_date"] not in summaries
        )
        raise RuntimeError(f"API balance summaries missing selected dates: {missing}")

    detail_rows, detail_summary, detail_fetch_errors = fetch_sampled_detail_windows(
        sample_plan, source_dir
    )
    if detail_rows:
        detail_info = base.inspect_detail_rows(detail_rows)
    else:
        detail_info = {
            "totals": {},
            "counts": {},
            "published_totals": {},
            "account_type_labels": [],
            "field_names": [],
            "duplicate_rows": 0,
        }
    reconciliation_rows = base.reconcile_table_i_ii(selected_summaries, detail_info)
    reconciliations = {row["record_date"]: row for row in reconciliation_rows}

    downloaded: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=PDF_WORKERS) as executor:
        futures = {
            executor.submit(fetch_pdf_document, item["statement_date"], source_dir): item["statement_date"]
            for item in sample_plan
        }
        for future in as_completed(futures):
            day = futures[future]
            downloaded[day] = future.result()

    records = []
    selection_reasons = {
        item["statement_date"]: item["selection_reasons"] for item in sample_plan
    }
    for day in sorted(downloaded):
        record = downloaded[day]
        record["selection_reasons"] = selection_reasons[day]
        if record.get("available"):
            record["pdf_api_comparison"] = compare_pdf_to_api(record, summaries.get(day))
        else:
            record["pdf_api_comparison"] = {
                "comparable": False,
                "reason": record.get("error") or "PDF unavailable",
            }
        record["api_table_i_table_ii_reconciliation"] = reconciliations.get(
            day, {"reconciles": False, "reason": "API reconciliation missing"}
        )
        records.append(record)

    gate = evaluate_pilot_records(records)
    fatal_errors = list(detail_fetch_errors)
    fatal_errors.extend(
        f"{item.get('requested_statement_date')}: {item.get('error')}"
        for item in records
        if item.get("fatal_transport_error") or item.get("fatal_processing_error")
    )
    producer_counts: dict[str, int] = {}
    for item in records:
        producer = item.get("producer") or "MISSING"
        producer_counts[producer] = producer_counts.get(producer, 0) + 1
    creation_deltas: dict[str, int] = {}
    for item in records:
        delta = item.get("creation_date_calendar_days_after_statement")
        key = str(delta) if delta is not None else "MISSING_OR_UNPARSEABLE"
        creation_deltas[key] = creation_deltas.get(key, 0) + 1

    date_digest = hashlib.sha256(("\n".join(statement_dates) + "\n").encode()).hexdigest()
    sample_digest = hashlib.sha256(
        ("\n".join(item["statement_date"] for item in sample_plan) + "\n").encode()
    ).hexdigest()
    execution_status = "ERROR" if fatal_errors else "COMPLETED"

    return {
        "task": "Treasury DTS monthly/transition stratified published-PDF body and vintage-metadata pilot",
        "candidate_id": "QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": execution_status,
        "technical_pilot_status": "PASSED" if gate["passed"] and not fatal_errors else "FAILED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_acceptance_reason": (
            "A stratified body sample can test archive structure, parser stability and API consistency, "
            "but cannot establish first-release status or complete revision history for all historical PDFs. "
            "Embedded CreationDate is document metadata, not an authoritative first-publication timestamp; "
            "HTTP Last-Modified is retained only as a hosting header."
        ),
        "api": {
            "operating_cash_balance": {
                key: value for key, value in ocb.items() if key != "rows"
            },
            "deposits_withdrawals_sample": detail_summary,
            "unique_statement_dates": len(statement_dates),
            "first_statement_date": statement_dates[0],
            "last_statement_date": statement_dates[-1],
            "statement_date_list_sha256": date_digest,
            "balance_parser_issue_count": len(balance_info["issues"]),
            "balance_summary_count": len(balance_info["summaries"]),
            "detail_account_type_labels": detail_info["account_type_labels"],
            "detail_fetch_errors": detail_fetch_errors,
        },
        "sample_design": {
            "selection": "lower-median available statement date for every calendar month, plus fixed historical and transition anchors",
            "monthly_sample_count": len({
                item["statement_date"][:7] for item in sample_plan
                if "monthly_lower_median" in item["selection_reasons"]
            }),
            "anchor_dates": list(ANCHOR_DATES),
            "sample_count": len(sample_plan),
            "sample_dates_sha256": sample_digest,
            "first_sample_date": sample_plan[0]["statement_date"],
            "last_sample_date": sample_plan[-1]["statement_date"],
            "sample_plan": sample_plan,
        },
        "summary": {
            "pdf_available_count": sum(bool(item.get("available")) for item in records),
            "pdf_filename_date_match_count": sum(
                bool(item.get("statement_date_matches_requested_filename")) for item in records
            ),
            "table_i_balance_complete_count": sum(
                bool(item.get("table_i_balance_values_complete")) for item in records
            ),
            "pdf_api_balance_comparable_count": sum(
                bool(item.get("pdf_api_comparison", {}).get("comparable")) for item in records
            ),
            "pdf_api_balance_within_1m_count": sum(
                bool(item.get("pdf_api_comparison", {}).get("all_values_within_1m")) for item in records
            ),
            "api_table_i_table_ii_reconciliation_pass_count": sum(
                bool(item.get("api_table_i_table_ii_reconciliation", {}).get("reconciles"))
                for item in records
            ),
            "creation_date_present_count": sum(bool(item.get("creation_date")) for item in records),
            "modification_date_present_count": sum(bool(item.get("modification_date")) for item in records),
            "etag_matches_body_md5_count": sum(
                item.get("etag_matches_body_md5") is True for item in records
            ),
            "etag_md5_comparison_available_count": sum(
                item.get("etag_matches_body_md5") is not None for item in records
            ),
            "creation_date_delta_days_distribution": creation_deltas,
            "producer_distribution": producer_counts,
            "http_last_modified_distribution": {
                value: sum(item.get("last_modified") == value for item in records)
                for value in sorted({item.get("last_modified") for item in records if item.get("last_modified")})
            },
            "technical_gate": gate,
            "fatal_errors": fatal_errors,
            "elapsed_seconds": round(time.monotonic() - started, 2),
        },
        "records": records,
        "unresolved_acceptance_gates": [
            "All 5,312 historical PDF bodies have not been inspected; this pilot samples one date per month plus anchors.",
            "No authoritative archive-wide first-release or revision-history contract has been established.",
            "Embedded CreationDate/ModDate can be set during document generation or later reprocessing and are not independently authenticated.",
            "HTTP Last-Modified is not a reliable historical publication timestamp.",
            "The exact timezone for the Treasury-stated 4:00 p.m. following-business-day availability footnote is not specified in the sampled PDF text.",
        ],
        "next_action": (
            "If the technical pilot passes, review parser and metadata stability before authorizing a bounded full-history PDF extraction. "
            "Even a successful full extraction would not prove first-release status without an authoritative revision/vintage policy. "
            "Keep the candidate unadmitted until the source and publication-time policy is defensible."
            if gate["passed"] and not fatal_errors
            else "Diagnose the exact failed sample dates, parser paths or API reconciliations. Do not start a model/backtest or relax the source gates."
        ),
    }


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-dir", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    source_dir = Path(args.source_dir)
    try:
        result = run_pilot(source_dir)
    except Exception as exc:
        result = {
            "task": "Treasury DTS monthly/transition stratified published-PDF body and vintage-metadata pilot",
            "candidate_id": "QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01",
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "ERROR",
            "technical_pilot_status": "FAILED",
            "source_acceptance": "NOT_ACCEPTED",
            "errors": [f"{type(exc).__name__}: {exc}"],
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("execution_status=" + str(result.get("execution_status")))
    print("technical_pilot_status=" + str(result.get("technical_pilot_status")))
    print("source_acceptance=" + str(result.get("source_acceptance")))
    print("sample_count=" + str(result.get("sample_design", {}).get("sample_count")))
    print("fatal_errors=" + str(result.get("summary", {}).get("fatal_errors", result.get("errors"))))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
