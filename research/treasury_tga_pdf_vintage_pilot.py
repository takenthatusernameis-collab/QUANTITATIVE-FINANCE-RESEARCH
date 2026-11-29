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

# Full-history Table II requires 492 pages on the current source snapshot.
# Keep the ordinary 100-page limit for normal calls and impose explicit global bounds here.
MAX_FULL_HISTORY_API_PAGES = 600
MAX_FULL_HISTORY_API_BYTES = 1_000_000_000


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


def select_full_history_dates(statement_dates: list[str]) -> list[dict]:
    """Select every unique published statement date for a bounded full-history audit."""
    if not statement_dates:
        raise ValueError("statement-date inventory is empty")
    if len(set(statement_dates)) != len(statement_dates):
        raise ValueError("statement-date inventory contains duplicate dates")
    normalized = sorted(statement_dates)
    for day in normalized:
        date.fromisoformat(day)
    return [
        {"statement_date": day, "selection_reasons": ["full_history"]}
        for day in normalized
    ]


def fetch_all_api_rows(
    endpoint: str,
    tag: str,
    source_dir: Path,
    *,
    max_pages: int = base.MAX_PAGES,
    max_total_bytes: int = base.MAX_API_BYTES * base.MAX_PAGES,
) -> dict:
    """Fetch all pages with explicit page and cumulative-byte bounds."""
    if max_pages < 1 or max_total_bytes < 1:
        raise ValueError("API pagination and byte bounds must be positive")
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
    if total_pages > max_pages:
        raise RuntimeError(
            f"{tag} API pagination exceeds bound: {total_pages} pages (limit {max_pages})"
        )

    total_bytes = len(raw)
    if total_bytes > max_total_bytes:
        raise RuntimeError(
            f"{tag} API response bytes exceed bound: {total_bytes} > {max_total_bytes}"
        )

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
            total_bytes += len(page_raw)
            if total_bytes > max_total_bytes:
                raise RuntimeError(
                    f"{tag} API response bytes exceed bound: {total_bytes} > {max_total_bytes}"
                )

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
        "response_bytes": total_bytes,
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



def parse_pdf_text_compact(text: str) -> dict:
    """Parse modern Table I when PDF extraction concatenates adjacent text runs.

    Compact extraction is deliberately conservative: it accepts only comma-grouped
    amounts, whose boundaries remain identifiable after whitespace has disappeared.
    Unseparated small values are left missing rather than guessed or merged.
    """
    compact = re.sub(r"\s+", "", text).lower()
    compact = re.sub(r"[\u2010-\u2015\u2212]", "-", compact)
    date_match = re.search(
        r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday),"
        r"(january|february|march|april|may|june|july|august|september|october|november|december)"
        r"(\d{1,2}),(\d{4})",
        compact,
    )
    statement_date = None
    if date_match:
        statement_date = datetime.strptime(
            f"{date_match.group(1).title()} {date_match.group(2)} {date_match.group(3)}",
            "%B %d %Y",
        ).date().isoformat()

    table_i_heading = re.search(r"tablei-operatingcashbalance", compact)
    table_ii_pattern = r"tableii-depositsandwithdrawalsofoperatingcash"
    table_ii_any = re.search(table_ii_pattern, compact)
    table_ii_heading = (
        re.search(table_ii_pattern, compact[table_i_heading.end():])
        if table_i_heading
        else None
    )
    table_i_section = (
        compact[table_i_heading.end():table_i_heading.end() + table_ii_heading.start()]
        if table_i_heading and table_ii_heading
        else ""
    )

    def amount_after_compact_label(label: str):
        match = re.search(
            re.escape(label) + r"\$?(\d{1,3}(?:,\d{3})+)",
            table_i_section,
        )
        return base.parse_money(match.group(1)) if match else None

    values = {
        "opening_usd_millions": amount_after_compact_label(
            "treasurygeneralaccount(tga)openingbalance"
        ),
        "closing_usd_millions": amount_after_compact_label(
            "treasurygeneralaccount(tga)closingbalance"
        ),
        "deposits_usd_millions": amount_after_compact_label(
            "totaltgadeposits(tableii)"
        ),
        "withdrawals_usd_millions": amount_after_compact_label(
            "totaltgawithdrawals(tableii)(-)"
        ),
    }
    return {
        "statement_date": statement_date,
        "following_business_day_4pm_footnote_present": has_publication_footnote(text),
        "table_i_values_usd_millions": values,
        "table_i_balance_values_complete": (
            values["opening_usd_millions"] is not None
            and values["closing_usd_millions"] is not None
        ),
        "table_i_flow_values_complete": (
            values["deposits_usd_millions"] is not None
            and values["withdrawals_usd_millions"] is not None
        ),
        "table_ii_present": table_ii_any is not None,
        "text_length": len(text),
    }


def strip_balance_footnote_markers(text: str) -> str:
    """Remove superscript-style 1/ markers between TGA balance labels and amounts."""
    return re.sub(
        r"(Treasury\\s+General\\s+Account\\s*\\(TGA\\)\\s+(?:Opening|Closing)\\s+Balance)\\s*\\d+\\s*/",
        r"\\1",
        text,
        flags=re.IGNORECASE,
    )


def parse_pdf_text_best_effort(layout_text: str, plain_text: str) -> tuple[dict, str]:
    """Prefer complete layout/plain parses, then use a conservative compact fallback."""
    candidates = []
    preference = {
        "layout": 3,
        "plain": 2,
        "layout_compact": 1,
        "plain_compact": 0,
    }
    for mode, text in (("layout", layout_text), ("plain", plain_text)):
        normalized_text = strip_balance_footnote_markers(text)
        try:
            parsed = base.parse_pdf_text(normalized_text)
            score = (
                10 * bool(parsed.get("table_i_balance_values_complete"))
                + 4 * bool(parsed.get("table_ii_present"))
                + 3 * bool(parsed.get("table_i_flow_values_complete"))
                + 2 * bool(parsed.get("statement_date"))
            )
            candidates.append((score, preference[mode], parsed, mode))
        except Exception:
            pass

        try:
            compact_parsed = parse_pdf_text_compact(normalized_text)
            compact_score = (
                10 * bool(compact_parsed.get("table_i_balance_values_complete"))
                + 4 * bool(compact_parsed.get("table_ii_present"))
                + 3 * bool(compact_parsed.get("table_i_flow_values_complete"))
                + 2 * bool(compact_parsed.get("statement_date"))
            )
            candidates.append((
                compact_score,
                preference[f"{mode}_compact"],
                compact_parsed,
                f"{mode}_compact",
            ))
        except Exception:
            pass

    if not candidates:
        raise ValueError("Neither PDF layout nor plain-text extraction produced a parse result")
    _, _, parsed, mode = max(candidates, key=lambda item: (item[0], item[1]))
    return parsed, mode


def has_publication_footnote(*texts: str) -> bool:
    """Match the 4 p.m. availability note despite PDF extraction splitting words."""
    compact = re.sub(r"\s+", "", "\n".join(texts)).lower()
    return "availableby4:00p.m.thefollowingbusinessday" in compact


def inspect_legacy_total_operating_balance(ocb_rows: list[dict]) -> dict:
    """Sum every legacy Table I account row; the Table II net-flow identity is aggregate."""
    balances: dict[str, dict] = {}
    for row in ocb_rows:
        day = str(row.get("record_date", ""))[:10]
        if not day or date.fromisoformat(day) >= base.CLOSE_SCHEMA_CUTOFF:
            continue
        label = str(row.get("account_type", "")).strip().lower()
        if not label or "total" in label or "subtotal" in label:
            continue
        item = balances.setdefault(day, {
            "opening_usd_millions": 0.0,
            "closing_usd_millions": 0.0,
            "account_row_count": 0,
            "invalid_rows": 0,
            "account_labels": set(),
        })
        opening = base.parse_money(row.get("open_today_bal"))
        closing = base.parse_money(row.get("close_today_bal"))
        item["account_labels"].add(str(row.get("account_type", "")).strip())
        if opening is None or closing is None:
            item["invalid_rows"] += 1
            continue
        item["opening_usd_millions"] += opening
        item["closing_usd_millions"] += closing
        item["account_row_count"] += 1
    for item in balances.values():
        item["account_labels"] = sorted(item["account_labels"])
    return balances


def inspect_legacy_all_account_detail_rows(rows: list[dict]) -> dict:
    """Sum deposits/withdrawals across legacy operating accounts, including T&L transfers."""
    totals: dict[str, dict] = {}
    counts: dict[str, dict] = {}
    invalid_rows: dict[str, int] = {}
    labels = set()
    for row in rows:
        day = str(row.get("record_date", ""))[:10]
        account = str(row.get("account_type", "")).strip()
        account_lower = account.lower()
        if not day or not account_lower or "total" in account_lower or "subtotal" in account_lower:
            continue
        kind_raw = str(row.get("transaction_type", "")).lower()
        kind = "deposits" if "deposit" in kind_raw else "withdrawals" if "withdraw" in kind_raw else None
        if not kind:
            continue
        category = str(row.get("transaction_catg", row.get("transaction_category", ""))).strip().lower()
        if "total" in category or "subtotal" in category:
            continue
        amount = base.parse_money(row.get("transaction_today_amt"))
        if amount is None:
            invalid_rows[day] = invalid_rows.get(day, 0) + 1
            continue
        labels.add(account)
        totals.setdefault(day, {"deposits": 0.0, "withdrawals": 0.0})
        counts.setdefault(day, {"deposits": 0, "withdrawals": 0})
        totals[day][kind] += amount
        counts[day][kind] += 1
    return {
        "totals": totals,
        "counts": counts,
        "invalid_rows": invalid_rows,
        "account_type_labels": sorted(labels),
    }


def reconcile_sampled_table_i_ii(
    summaries: list[dict], ocb_rows: list[dict], detail_rows: list[dict]
) -> list[dict]:
    """Use matching accounting boundaries: aggregate operating cash pre-2022, TGA post-2022."""
    legacy_balances = inspect_legacy_total_operating_balance(ocb_rows)
    legacy_details = inspect_legacy_all_account_detail_rows(detail_rows)
    modern_details = (
        base.inspect_detail_rows(detail_rows)
        if detail_rows
        else {"totals": {}, "counts": {}, "published_totals": {}}
    )
    results = []
    for summary in summaries:
        day = summary["record_date"]
        if date.fromisoformat(day) < base.CLOSE_SCHEMA_CUTOFF:
            balance = legacy_balances.get(day)
            flow = legacy_details["totals"].get(day, {})
            counts = legacy_details["counts"].get(day, {})
            deposits = flow.get("deposits")
            withdrawals = flow.get("withdrawals")
            deposit_count = counts.get("deposits", 0)
            withdrawal_count = counts.get("withdrawals", 0)
            valid = (
                balance is not None
                and balance["account_row_count"] > 0
                and balance["invalid_rows"] == 0
                and deposits is not None
                and withdrawals is not None
                and deposit_count > 0
                and withdrawal_count > 0
                and legacy_details["invalid_rows"].get(day, 0) == 0
            )
            if not valid:
                results.append({
                    "record_date": day,
                    "basis": "legacy_total_operating_balance_vs_all_account_table_ii_net_flow",
                    "reconciles": False,
                    "reason": "missing_or_invalid_legacy_account_balance_or_detail_rows",
                })
                continue
            balance_change = (
                balance["closing_usd_millions"] - balance["opening_usd_millions"]
            )
            net_flow = deposits - withdrawals
            residual = balance_change - net_flow
            tolerance = max(2.0, 1.0 + 0.5 * (deposit_count + withdrawal_count))
            results.append({
                "record_date": day,
                "basis": "legacy_total_operating_balance_vs_all_account_table_ii_net_flow",
                "legacy_account_labels": balance["account_labels"],
                "legacy_account_row_count": balance["account_row_count"],
                "federal_reserve_account_change_usd_millions": (
                    summary["closing_usd_millions"] - summary["opening_usd_millions"]
                ),
                "total_operating_balance_opening_usd_millions": balance["opening_usd_millions"],
                "total_operating_balance_closing_usd_millions": balance["closing_usd_millions"],
                "total_operating_balance_change_usd_millions": balance_change,
                "table_ii_all_account_deposits_usd_millions": deposits,
                "table_ii_all_account_withdrawals_usd_millions": withdrawals,
                "table_ii_all_account_net_flow_usd_millions": net_flow,
                "table_ii_deposit_rows": deposit_count,
                "table_ii_withdrawal_rows": withdrawal_count,
                "residual_usd_millions": residual,
                "rounding_tolerance_usd_millions": tolerance,
                "reconciles": abs(residual) <= tolerance,
            })
        else:
            modern = base.reconcile_table_i_ii([summary], modern_details)[0]
            modern["basis"] = "post_2022_tga_table_i_vs_tga_table_ii"
            results.append(modern)
    return results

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
        layout_text = "\n".join(
            page.extract_text(extraction_mode="layout") or "" for page in reader.pages
        )
        plain_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        parsed, extraction_mode = parse_pdf_text_best_effort(layout_text, plain_text)
        publication_footnote = has_publication_footnote(layout_text, plain_text)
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
        "extraction_mode": extraction_mode,
        "following_business_day_4pm_footnote_present": publication_footnote,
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


def run_pilot(source_dir: Path, full_history: bool = False) -> dict:
    started = time.monotonic()
    ocb = fetch_all_api_rows(base.OCB, "ocb", source_dir)

    statement_dates, date_duplicates = base.collect_statement_dates(ocb["rows"])
    if date_duplicates or ocb["duplicate_rows"]:
        raise RuntimeError(
            "Operating Cash Balance full-history duplicate rows detected: "
            f"statement_date_duplicates={date_duplicates}, ocb_rows={ocb['duplicate_rows']}"
        )
    sample_plan = (
        select_full_history_dates(statement_dates)
        if full_history
        else select_sample_dates(statement_dates)
    )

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

    if full_history:
        detail = fetch_all_api_rows(
            base.DW,
            "dw",
            source_dir,
            max_pages=MAX_FULL_HISTORY_API_PAGES,
            max_total_bytes=MAX_FULL_HISTORY_API_BYTES,
        )
        if detail["duplicate_rows"]:
            raise RuntimeError(
                "Deposits/Withdrawals full-history duplicate rows detected: "
                f"{detail['duplicate_rows']}"
            )
        detail_dates = {
            str(row.get("record_date", ""))[:10]
            for row in detail["rows"]
            if str(row.get("record_date", ""))
        }
        missing_detail_dates = sorted(set(statement_dates) - detail_dates)
        extra_detail_dates = sorted(detail_dates - set(statement_dates))
        detail_rows = detail["rows"]
        detail_summary = {
            "mode": "full_history_paginated_api",
            "row_count": detail["row_count"],
            "total_count": detail["total_count"],
            "total_pages": detail["total_pages"],
            "response_bytes": detail["response_bytes"],
            "page_row_counts": detail["page_row_counts"],
            "duplicate_rows": detail["duplicate_rows"],
            "unique_record_dates": len(detail_dates),
            "missing_statement_date_count": len(missing_detail_dates),
            "missing_statement_dates": missing_detail_dates[:100],
            "extra_record_date_count": len(extra_detail_dates),
            "extra_record_dates": extra_detail_dates[:100],
            "sha256": detail["sha256"],
        }
        detail_fetch_errors = []
    else:
        detail_rows, detail_summary, detail_fetch_errors = fetch_sampled_detail_windows(
            sample_plan, source_dir
        )
    reconciliation_rows = reconcile_sampled_table_i_ii(
        selected_summaries, ocb["rows"], detail_rows
    )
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
        "task": (
            "Treasury DTS full-history published-PDF body and vintage-metadata audit"
            if full_history
            else "Treasury DTS monthly/transition stratified published-PDF body and vintage-metadata pilot"
        ),
        "candidate_id": "QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01",
        "full_history": full_history,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": execution_status,
        "technical_pilot_status": "PASSED" if gate["passed"] and not fatal_errors else "FAILED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_acceptance_reason": (
            (
                "A full-history body extraction validates the current archive snapshot and API consistency, "
                "but cannot establish first-release status or a complete revision history for historical PDFs. "
                if full_history
                else "A stratified body sample can test archive structure, parser stability and API consistency, "
                "but cannot establish first-release status or complete revision history for all historical PDFs. "
            )
            + "Embedded CreationDate is document metadata, not an authoritative first-publication timestamp; "
            + "HTTP Last-Modified is retained only as a hosting header."
        ),
        "api": {
            "operating_cash_balance": {
                key: value for key, value in ocb.items() if key != "rows"
            },
            "deposits_withdrawals_scope": detail_summary,
            "unique_statement_dates": len(statement_dates),
            "first_statement_date": statement_dates[0],
            "last_statement_date": statement_dates[-1],
            "statement_date_list_sha256": date_digest,
            "balance_parser_issue_count": len(balance_info["issues"]),
            "balance_summary_count": len(balance_info["summaries"]),
            "detail_account_type_labels": sorted({
                str(row.get("account_type", "")).strip()
                for row in detail_rows if str(row.get("account_type", "")).strip()
            }),
            "detail_fetch_errors": detail_fetch_errors,
        },
        "sample_design": {
            "selection": (
                "all unique statement dates from the full Operating Cash Balance API inventory"
                if full_history
                else "lower-median available statement date for every calendar month, plus fixed historical and transition anchors"
            ),
            "scope": "full_history" if full_history else "monthly_transition_sample",
            "monthly_sample_count": len({
                item["statement_date"][:7] for item in sample_plan
                if "monthly_lower_median" in item["selection_reasons"]
            }),
            "anchor_dates": [] if full_history else list(ANCHOR_DATES),
            "sample_count": len(sample_plan),
            "sample_dates_sha256": sample_digest,
            "first_sample_date": sample_plan[0]["statement_date"],
            "last_sample_date": sample_plan[-1]["statement_date"],
            "sample_plan": sample_plan,
        },
        "summary": {
            "full_history": full_history,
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
        "unresolved_acceptance_gates": (
            [
                "The full-history extraction covers the current archive snapshot only; it does not reveal whether a dated PDF was later replaced or revised."
            ]
            if full_history
            else [
                "All 5,312 historical PDF bodies have not been inspected; this pilot samples one date per month plus anchors."
            ]
        ) + [
            "No authoritative archive-wide first-release or revision-history contract has been established.",
            "Embedded CreationDate/ModDate can be set during document generation or later reprocessing and are not independently authenticated.",
            "HTTP Last-Modified is not a reliable historical publication timestamp.",
            "The exact timezone for the Treasury-stated 4:00 p.m. following-business-day availability footnote is not specified in the sampled PDF text.",
        ],
        "next_action": (
            (
                "Full-history PDF body, API reconciliation and parser gates pass. Keep the candidate unadmitted until the archive revision/vintage semantics and publication-time policy are defensible; do not start a model/backtest yet."
                if full_history
                else "The stratified technical pilot passes. A bounded full-history extraction is justified to verify current-archive coverage and parser/API consistency, but it cannot prove first-release status without an authoritative revision/vintage policy. Keep the candidate unadmitted."
            )
            if gate["passed"] and not fatal_errors
            else "Diagnose the exact failed dates, parser paths or API reconciliations. Do not start a model/backtest or relax the source gates."
        ),
    }


def build_compact_summary(
    result: dict,
    *,
    full_manifest_sha256: str | None = None,
    max_failures: int = 100,
) -> dict:
    """Return a bounded, log-friendly summary without copying per-document records."""
    if max_failures < 0:
        raise ValueError("max_failures must be non-negative")

    summary = result.get("summary") or {}
    gate = summary.get("technical_gate") or {}
    api = result.get("api") or {}
    ocb = api.get("operating_cash_balance") or {}
    dw = api.get("deposits_withdrawals_scope") or {}
    records = result.get("records") or []
    raw_failures = gate.get("failures") or []
    failures = [str(item) for item in raw_failures] if isinstance(raw_failures, list) else []

    failure_type_counts: dict[str, int] = {}
    for failure in failures:
        failure_type = failure.split(":", 1)[1] if ":" in failure else failure
        failure_type_counts[failure_type] = failure_type_counts.get(failure_type, 0) + 1

    def pick_fields(source: dict, names: tuple[str, ...]) -> dict:
        return {name: source[name] for name in names if name in source}

    def record_count(name: str) -> int:
        return sum(
            1 for item in records
            if isinstance(item, dict) and item.get(name) is True
        )

    def top_counts(values: dict) -> list[dict]:
        return [
            {"value": key, "count": count}
            for key, count in sorted(
                values.items(),
                key=lambda item: (-int(item[1]), str(item[0])),
            )[:10]
        ]

    return {
        "task": result.get("task"),
        "candidate_id": result.get("candidate_id"),
        "source_commit_sha": result.get("source_commit_sha"),
        "workflow_run_id": result.get("workflow_run_id"),
        "workflow_run_attempt": result.get("workflow_run_attempt"),
        "retrieved_at_utc": result.get("retrieved_at_utc"),
        "execution_status": result.get("execution_status"),
        "technical_pilot_status": result.get("technical_pilot_status"),
        "source_acceptance": result.get("source_acceptance"),
        "source_acceptance_reason": result.get("source_acceptance_reason"),
        "full_manifest_sha256": full_manifest_sha256 or result.get("full_manifest_sha256"),
        "api": {
            "operating_cash_balance": pick_fields(
                ocb,
                ("row_count", "total_count", "total_pages", "response_bytes", "duplicate_rows", "sha256"),
            ),
            "deposits_withdrawals_scope": pick_fields(
                dw,
                (
                    "mode", "row_count", "total_count", "total_pages", "response_bytes",
                    "duplicate_rows", "unique_record_dates", "missing_statement_date_count",
                    "extra_record_date_count", "sha256",
                ),
            ),
            "unique_statement_dates": api.get("unique_statement_dates"),
            "first_statement_date": api.get("first_statement_date"),
            "last_statement_date": api.get("last_statement_date"),
            "statement_date_list_sha256": api.get("statement_date_list_sha256"),
            "balance_parser_issue_count": api.get("balance_parser_issue_count"),
            "balance_summary_count": api.get("balance_summary_count"),
            "detail_account_type_labels": api.get("detail_account_type_labels"),
            "detail_fetch_errors": api.get("detail_fetch_errors"),
        },
        "sample_design": pick_fields(
            result.get("sample_design") or {},
            ("scope", "sample_count", "sample_dates_sha256", "first_sample_date", "last_sample_date"),
        ),
        "summary": {
            "full_history": summary.get("full_history"),
            "records_count": len(records),
            "pdf_available_count": summary.get("pdf_available_count"),
            "pdf_filename_date_match_count": summary.get("pdf_filename_date_match_count"),
            "table_i_balance_complete_count": summary.get("table_i_balance_complete_count"),
            "table_i_flow_values_complete_count": record_count("table_i_flow_values_complete"),
            "table_ii_present_count": record_count("table_ii_present"),
            "publication_footnote_present_count": record_count("following_business_day_4pm_footnote_present"),
            "pdf_api_balance_comparable_count": summary.get("pdf_api_balance_comparable_count"),
            "pdf_api_balance_within_1m_count": summary.get("pdf_api_balance_within_1m_count"),
            "api_table_i_table_ii_reconciliation_pass_count": summary.get(
                "api_table_i_table_ii_reconciliation_pass_count"
            ),
            "creation_date_present_count": summary.get("creation_date_present_count"),
            "modification_date_present_count": summary.get("modification_date_present_count"),
            "etag_matches_body_md5_count": summary.get("etag_matches_body_md5_count"),
            "etag_md5_comparison_available_count": summary.get("etag_md5_comparison_available_count"),
            "creation_date_delta_days_distribution": summary.get("creation_date_delta_days_distribution"),
            "producer_top10": top_counts(summary.get("producer_distribution") or {}),
            "http_last_modified_top10": top_counts(summary.get("http_last_modified_distribution") or {}),
            "technical_gate": {
                "passed": gate.get("passed"),
                "failed_sample_count": gate.get("failed_sample_count"),
                "failure_type_counts": dict(sorted(failure_type_counts.items())),
                "failures": failures[:max_failures],
                "truncated_failure_count": max(0, len(failures) - max_failures),
            },
            "fatal_errors": summary.get("fatal_errors", result.get("errors", [])),
            "elapsed_seconds": summary.get("elapsed_seconds"),
        },
        "unresolved_acceptance_gates": result.get("unresolved_acceptance_gates"),
        "next_action": result.get("next_action"),
    }


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-dir", required=True)
    parser.add_argument("--full-history", action="store_true")
    args = parser.parse_args()
    output = Path(args.output)
    source_dir = Path(args.source_dir)
    try:
        result = run_pilot(source_dir, full_history=args.full_history)
    except Exception as exc:
        result = {
            "task": (
                "Treasury DTS full-history published-PDF body and vintage-metadata audit"
                if args.full_history
                else "Treasury DTS monthly/transition stratified published-PDF body and vintage-metadata pilot"
            ),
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
