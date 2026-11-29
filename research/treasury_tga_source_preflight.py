#!/usr/bin/env python3
"""Read-only, bounded feasibility audit for Treasury DTS/TGA source semantics."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts"
OCB = BASE + "/operating_cash_balance"
DW = BASE + "/deposits_withdrawals_operating_cash"
PDF_BASE = "https://fiscaldata.treasury.gov/static-data/published-reports/dts/DailyTreasuryStatement_"
LABEL_CUTOFF = date(2021, 10, 1)
CLOSE_SCHEMA_CUTOFF = date(2022, 4, 18)
MAX_API_BYTES = 8_000_000
MAX_PDF_BYTES = 20_000_000
MAX_PAGES = 100
RETRY_STATUSES = {429, 500, 502, 503, 504}


def get_bytes(url: str, params: dict | None = None, *, timeout_seconds: int = 30, max_bytes: int = MAX_API_BYTES):
    full_url = url + ("?" + urlencode(params, safe=":,()") if params else "")
    request = Request(full_url, headers={
        "User-Agent": "QFR-public-research/1.0",
        "Accept": "application/json,application/pdf,*/*",
    })
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise RuntimeError(f"Response exceeded bounded {max_bytes}-byte limit: {full_url}")
            return response.status, body, full_url, response.headers.get("Content-Type", "")
    except HTTPError as exc:
        body = exc.read(max_bytes + 1)
        if len(body) > max_bytes:
            body = body[:max_bytes]
        return exc.code, body, full_url, exc.headers.get("Content-Type", "")
    except URLError as exc:
        raise RuntimeError(f"Network error for {full_url}: {exc}") from exc


def request_bytes(url: str, params: dict | None = None, *, timeout_seconds: int = 30, max_bytes: int = MAX_API_BYTES):
    for attempt in range(3):
        try:
            status, body, full_url, content_type = get_bytes(
                url, params, timeout_seconds=timeout_seconds, max_bytes=max_bytes
            )
        except RuntimeError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
            continue
        if status in RETRY_STATUSES and attempt < 2:
            time.sleep(2 ** attempt)
            continue
        return status, body, full_url, content_type
    raise RuntimeError("Bounded request retries exhausted")


def parse_money(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none", "n/a"}:
        return None
    text = text.replace("$", "").replace(",", "").replace(" ", "")
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    return float(number)


def fingerprint(row: dict) -> str:
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fingerprints_overlap(page1: list[dict], page2: list[dict]) -> bool:
    return bool({fingerprint(row) for row in page1} & {fingerprint(row) for row in page2})


def read_payload(raw: bytes, url: str) -> dict:
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Invalid JSON response from {url}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise RuntimeError(f"Unexpected Fiscal Data response schema from {url}")
    if not isinstance(payload.get("meta"), dict):
        raise RuntimeError(f"Missing Fiscal Data pagination metadata from {url}")
    return payload


def page_metadata(payload: dict) -> tuple[int, int]:
    meta = payload["meta"]
    try:
        total_count = int(meta.get("total-count", meta.get("total_count")))
        total_pages = int(meta.get("total-pages", meta.get("total_pages")))
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Invalid Fiscal Data pagination metadata: {meta}") from exc
    if total_count < 0 or total_pages < 0:
        raise RuntimeError(f"Negative Fiscal Data pagination metadata: {meta}")
    if total_count and total_pages < 1:
        raise RuntimeError(f"Non-empty result has no pages: {meta}")
    return total_count, total_pages


def fetch_window(endpoint: str, start: str, end: str, page_size: int, source_dir: Path, tag: str) -> dict:
    rows, page_counts, urls = [], [], []
    digest = hashlib.sha256()
    params_base = {
        "filter": f"record_date:gte:{start},record_date:lte:{end}",
        "sort": "record_date,src_line_nbr",
        "page[size]": page_size,
    }
    status, raw, url, content_type = request_bytes(endpoint, dict(params_base, **{"page[number]": 1}))
    if status != 200:
        raise RuntimeError(f"Fiscal Data HTTP {status} for {url}: {raw[:300]!r}")
    payload = read_payload(raw, url)
    total_count, total_pages = page_metadata(payload)
    if total_pages > MAX_PAGES:
        raise RuntimeError(f"Bounded sample unexpectedly requires {total_pages} pages")
    pages_to_fetch = max(total_pages, 1)
    for page in range(1, pages_to_fetch + 1):
        if page == 1:
            page_raw, page_url, page_payload = raw, url, payload
        else:
            status, page_raw, page_url, _ = request_bytes(
                endpoint, dict(params_base, **{"page[number]": page})
            )
            if status != 200:
                raise RuntimeError(f"Fiscal Data HTTP {status} on page {page}: {page_url}")
            page_payload = read_payload(page_raw, page_url)
            page_count, page_total = page_metadata(page_payload)
            if page_count != total_count or page_total != total_pages:
                raise RuntimeError(f"Pagination metadata changed during {tag} page {page}")
        batch = page_payload["data"]
        if not isinstance(batch, list):
            raise RuntimeError(f"Non-list data on {tag} page {page}")
        rows.extend(batch)
        page_counts.append(len(batch))
        urls.append(page_url)
        digest.update(page_raw)
        source_dir.mkdir(parents=True, exist_ok=True)
        (source_dir / f"{tag}_page_{page}.json").write_bytes(page_raw)
    if len(rows) != total_count:
        raise RuntimeError(f"Incomplete pagination for {tag}: expected {total_count}, retrieved {len(rows)}")
    duplicate_count = len(rows) - len({fingerprint(row) for row in rows})
    return {
        "rows": rows,
        "row_count": len(rows),
        "total_count": total_count,
        "total_pages": total_pages,
        "page_row_counts": page_counts,
        "duplicate_rows": duplicate_count,
        "sha256": digest.hexdigest(),
        "urls": urls,
        "content_type": content_type,
    }


def pagination_probe(endpoint: str, start: str, end: str, source_dir: Path, tag: str) -> dict:
    params = {
        "filter": f"record_date:gte:{start},record_date:lte:{end}",
        "sort": "record_date,src_line_nbr",
        "page[size]": 3,
        "page[number]": 1,
    }
    status1, raw1, url1, _ = request_bytes(endpoint, params)
    if status1 != 200:
        raise RuntimeError(f"Pagination probe HTTP {status1}: {url1}")
    first = read_payload(raw1, url1)
    total_count, total_pages = page_metadata(first)
    if total_pages < 2:
        return {
            "passed": False, "reason": "sample did not produce at least two pages",
            "total_count": total_count, "total_pages": total_pages, "urls": [url1],
        }
    params["page[number]"] = 2
    status2, raw2, url2, _ = request_bytes(endpoint, params)
    if status2 != 200:
        raise RuntimeError(f"Pagination probe page 2 HTTP {status2}: {url2}")
    second = read_payload(raw2, url2)
    count2, pages2 = page_metadata(second)
    if (count2, pages2) != (total_count, total_pages):
        raise RuntimeError("Pagination metadata changed between the first two pages")
    no_overlap = not fingerprints_overlap(first["data"], second["data"])
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"{tag}_pagination_page_1.json").write_bytes(raw1)
    (source_dir / f"{tag}_pagination_page_2.json").write_bytes(raw2)
    return {
        "passed": bool(no_overlap and len(first["data"]) == 3 and len(second["data"]) > 0),
        "total_count": total_count, "total_pages": total_pages,
        "page_1_rows": len(first["data"]), "page_2_rows": len(second["data"]),
        "no_duplicate_rows_across_pages_1_2": no_overlap,
        "urls": [url1, url2],
        "sha256_page_1": hashlib.sha256(raw1).hexdigest(),
        "sha256_page_2": hashlib.sha256(raw2).hexdigest(),
    }


def dataset_metadata(endpoint: str, source_dir: Path, tag: str) -> dict:
    params = {"sort": "-record_date", "page[size]": 1, "page[number]": 1}
    status, raw, url, content_type = request_bytes(endpoint, params)
    if status != 200:
        raise RuntimeError(f"Fiscal Data metadata HTTP {status}: {url}")
    payload = read_payload(raw, url)
    total_count, total_pages = page_metadata(payload)
    latest = payload["data"][0].get("record_date") if payload["data"] else None
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"{tag}_metadata_page_1.json").write_bytes(raw)
    return {
        "total_count": total_count,
        "total_pages_at_page_size_1": total_pages,
        "latest_record_date": latest,
        "field_names": sorted(payload["data"][0].keys()) if payload["data"] else [],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "url": url,
        "content_type": content_type,
    }


def inspect_balance_rows(rows: list[dict]) -> dict:
    required = {"record_date", "account_type", "close_today_bal", "open_today_bal"}
    fields = set().union(*(row.keys() for row in rows)) if rows else set()
    missing_fields = sorted(required - fields)
    if missing_fields:
        raise RuntimeError(f"Operating Cash Balance schema missing fields: {missing_fields}")
    grouped, labels = {}, {}
    for row in rows:
        day = str(row.get("record_date", ""))[:10]
        label = str(row.get("account_type", "")).strip()
        if not day:
            continue
        grouped.setdefault(day, []).append(row)
        labels.setdefault(day, set()).add(label)
    summaries, issues = [], []
    for day, day_rows in sorted(grouped.items()):
        day_date = date.fromisoformat(day)
        lower = [(row, str(row.get("account_type", "")).strip().lower()) for row in day_rows]
        if day_date < CLOSE_SCHEMA_CUTOFF:
            expected_label = "federal reserve account" if day_date < LABEL_CUTOFF else "treasury general account (tga)"
            candidates = [row for row, label in lower if label == expected_label]
            if not candidates and day_date >= LABEL_CUTOFF:
                candidates = [row for row, label in lower if label == "treasury general account"]
            if len(candidates) != 1:
                issues.append({"record_date": day, "reason": "ambiguous_or_missing_legacy_account_row",
                               "expected_account_label": expected_label, "candidate_count": len(candidates)})
                continue
            opening = parse_money(candidates[0].get("open_today_bal"))
            closing = parse_money(candidates[0].get("close_today_bal"))
            deposits = withdrawals = None
            close_field = "close_today_bal"
        else:
            opening_rows = [row for row, label in lower if "opening balance" in label]
            closing_rows = [row for row, label in lower if "closing balance" in label]
            deposit_rows = [row for row, label in lower if "total" in label and "deposit" in label]
            withdrawal_rows = [row for row, label in lower if "total" in label and "withdraw" in label]
            if any(len(group) != 1 for group in (opening_rows, closing_rows, deposit_rows, withdrawal_rows)):
                issues.append({"record_date": day, "reason": "ambiguous_or_missing_post_2022_table_i_rows",
                               "counts": {"opening": len(opening_rows), "closing": len(closing_rows),
                                          "deposits": len(deposit_rows), "withdrawals": len(withdrawal_rows)}})
                continue
            opening = parse_money(opening_rows[0].get("open_today_bal"))
            closing = parse_money(closing_rows[0].get("open_today_bal"))
            deposits = parse_money(deposit_rows[0].get("open_today_bal"))
            withdrawals = parse_money(withdrawal_rows[0].get("open_today_bal"))
            close_field = "open_today_bal"
        if opening is None or closing is None:
            issues.append({"record_date": day, "reason": "null_or_unparseable_opening_or_closing_balance",
                           "close_field_used": close_field})
            continue
        summaries.append({
            "record_date": day,
            "account_labels": sorted(labels[day]),
            "opening_usd_millions": opening,
            "closing_usd_millions": closing,
            "closing_field_used": close_field,
            "table_i_deposits_usd_millions": deposits,
            "table_i_withdrawals_usd_millions": withdrawals,
        })
    return {
        "field_names": sorted(fields),
        "unique_record_dates": len(grouped),
        "account_type_labels": sorted({label for values in labels.values() for label in values}),
        "summaries": summaries,
        "issues": issues,
        "duplicate_rows": len(rows) - len({fingerprint(row) for row in rows}),
    }


def inspect_detail_rows(rows: list[dict]) -> dict:
    required = {"record_date", "account_type", "transaction_type", "transaction_today_amt"}
    fields = set().union(*(row.keys() for row in rows)) if rows else set()
    missing_fields = sorted(required - fields)
    if missing_fields:
        raise RuntimeError(f"Deposits/Withdrawals schema missing fields: {missing_fields}")
    totals, counts, published_totals = {}, {}, {}
    labels = set()
    for row in rows:
        account = str(row.get("account_type", "")).lower()
        if "tga" not in account and "treasury general account" not in account and "federal reserve account" not in account:
            continue
        day = str(row.get("record_date", ""))[:10]
        kind_raw = str(row.get("transaction_type", "")).lower()
        kind = "deposits" if "deposit" in kind_raw else "withdrawals" if "withdraw" in kind_raw else None
        amount = parse_money(row.get("transaction_today_amt"))
        if not day or not kind or amount is None:
            continue
        category = str(row.get("transaction_catg", row.get("transaction_category", ""))).strip().lower()
        labels.add(str(row.get("account_type", "")).strip())
        account_total = "total" in account and (
            "treasury general account" in account or "federal reserve account" in account or "tga" in account
        )
        category_total = "total federal reserve account" in category or "total tga" in category
        if account_total or category_total:
            published_totals.setdefault(day, {})[kind] = amount
            continue
        if "total" in category or "subtotal" in category:
            continue
        totals.setdefault(day, {"deposits": 0.0, "withdrawals": 0.0})
        counts.setdefault(day, {"deposits": 0, "withdrawals": 0})
        totals[day][kind] += amount
        counts[day][kind] += 1
    return {
        "totals": totals, "counts": counts, "published_totals": published_totals,
        "account_type_labels": sorted(labels),
        "field_names": sorted(fields),
        "duplicate_rows": len(rows) - len({fingerprint(row) for row in rows}),
    }


def reconcile_table_i_ii(summaries: list[dict], detail: dict) -> list[dict]:
    results = []
    for summary in summaries:
        day = summary["record_date"]
        observed = detail["totals"].get(day, {})
        counts = detail["counts"].get(day, {})
        published = detail["published_totals"].get(day, {})
        deposits = observed.get("deposits")
        withdrawals = observed.get("withdrawals")
        dep_count, wd_count = counts.get("deposits", 0), counts.get("withdrawals", 0)
        if deposits is None or withdrawals is None or dep_count == 0 or wd_count == 0:
            results.append({"record_date": day, "reconciles": False, "reason": "missing_table_ii_detail_rows"})
            continue
        net_flow = deposits - withdrawals
        balance_change = summary["closing_usd_millions"] - summary["opening_usd_millions"]
        balance_residual = balance_change - net_flow
        balance_tolerance = max(2.0, 1.0 + 0.5 * (dep_count + wd_count))
        checks = {
            "balance_change_vs_table_ii_net_flow": {
                "balance_change_usd_millions": balance_change,
                "table_ii_net_flow_usd_millions": net_flow,
                "residual_usd_millions": balance_residual,
                "rounding_tolerance_usd_millions": balance_tolerance,
                "reconciles": abs(balance_residual) <= balance_tolerance,
            }
        }
        for kind, count in (("deposits", dep_count), ("withdrawals", wd_count)):
            table_i = summary.get(f"table_i_{kind}_usd_millions")
            if table_i is not None:
                tolerance = max(2.0, 1.0 + 0.5 * count)
                difference = observed[kind] - table_i
                checks[f"table_i_vs_table_ii_{kind}"] = {
                    "table_i_usd_millions": table_i,
                    "table_ii_category_sum_usd_millions": observed[kind],
                    "difference_usd_millions": difference,
                    "rounding_tolerance_usd_millions": tolerance,
                    "reconciles": abs(difference) <= tolerance,
                }
            published_value = published.get(kind)
            if published_value is not None:
                tolerance = max(2.0, 1.0 + 0.5 * count)
                difference = observed[kind] - published_value
                checks[f"published_table_ii_total_vs_category_sum_{kind}"] = {
                    "published_total_usd_millions": published_value,
                    "table_ii_category_sum_usd_millions": observed[kind],
                    "difference_usd_millions": difference,
                    "rounding_tolerance_usd_millions": tolerance,
                    "reconciles": abs(difference) <= tolerance,
                }
                if table_i is not None:
                    checks[f"published_table_ii_total_vs_table_i_{kind}"] = {
                        "published_table_ii_total_usd_millions": published_value,
                        "table_i_usd_millions": table_i,
                        "difference_usd_millions": published_value - table_i,
                        "reconciles": abs(published_value - table_i) <= 1.0,
                    }
        results.append({
            "record_date": day,
            "table_ii_deposits_usd_millions": deposits,
            "table_ii_withdrawals_usd_millions": withdrawals,
            "table_ii_deposit_rows": dep_count,
            "table_ii_withdrawal_rows": wd_count,
            "published_table_ii_totals": published,
            "checks": checks,
            "reconciles": all(value["reconciles"] for value in checks.values()),
        })
    return results


def check_label_transition(rows: list[dict]) -> dict:
    old_seen, new_seen = False, False
    old_labels, new_labels = set(), set()
    for row in rows:
        day = date.fromisoformat(str(row.get("record_date"))[:10])
        label = str(row.get("account_type", "")).strip()
        if day < LABEL_CUTOFF:
            old_labels.add(label)
            old_seen = old_seen or label.lower() == "federal reserve account"
        elif day < CLOSE_SCHEMA_CUTOFF:
            new_labels.add(label)
            new_seen = new_seen or "treasury general account" in label.lower()
    return {
        "old_federal_reserve_account_label_observed_before_2021_10_01": old_seen,
        "new_tga_label_observed_from_2021_10_01_before_schema_change": new_seen,
        "old_labels": sorted(old_labels), "new_labels": sorted(new_labels),
        "passed": old_seen and new_seen,
    }


def check_close_schema_transition(rows: list[dict]) -> dict:
    before, after = [], []
    for row in rows:
        label = str(row.get("account_type", "")).strip().lower()
        day = date.fromisoformat(str(row.get("record_date"))[:10])
        if day < CLOSE_SCHEMA_CUTOFF and label in {"federal reserve account", "treasury general account", "treasury general account (tga)"}:
            before.append(row)
        elif day >= CLOSE_SCHEMA_CUTOFF and "closing balance" in label:
            after.append(row)
    before_ok = bool(before) and all(parse_money(row.get("close_today_bal")) is not None for row in before)
    after_ok = bool(after) and all(
        parse_money(row.get("close_today_bal")) is None and parse_money(row.get("open_today_bal")) is not None
        for row in after
    )
    return {
        "pre_2022_04_18_balance_rows": len(before),
        "post_2022_04_18_closing_balance_rows": len(after),
        "pre_cutoff_close_today_bal_populated": before_ok,
        "post_cutoff_close_today_bal_null_and_open_today_bal_populated": after_ok,
        "passed": before_ok and after_ok,
    }


def amount_after_label(text: str, labels: tuple[str, ...]):
    for label in labels:
        match = re.search(re.escape(label) + r".{0,160}?\$?\s*([0-9][0-9,]*)", text, re.IGNORECASE | re.DOTALL)
        if match:
            return parse_money(match.group(1))
    return None


def parse_pdf_text(text: str) -> dict:
    date_match = re.search(
        r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})\b",
        text,
    )
    statement_date = None
    if date_match:
        statement_date = datetime.strptime(
            f"{date_match.group(1)} {date_match.group(2)} {date_match.group(3)}", "%B %d %Y"
        ).date().isoformat()

    # PDF text extraction can interleave columns and tables in content-stream order.
    # Restrict every value lookup to the actual Table I section and use layout extraction
    # at the caller so row labels remain associated with their own numeric columns.
    table_i_heading = re.search(
        r"\bTABLE\s+I\s*[—–-]\s*OPERATING\s+CASH\s+BALANCE\b",
        text,
        re.IGNORECASE,
    )
    table_ii_pattern = r"\bTABLE\s+II\s*[—–-]\s*DEPOSITS\s+AND\s+WITHDRAWALS\s+OF\s+OPERATING\s+CASH\b"
    table_ii_any = re.search(table_ii_pattern, text, re.IGNORECASE)
    table_ii_heading = (
        re.search(table_ii_pattern, text[table_i_heading.end():], re.IGNORECASE)
        if table_i_heading
        else None
    )
    table_i_section = (
        text[table_i_heading.end():table_i_heading.end() + table_ii_heading.start()]
        if table_i_heading and table_ii_heading
        else ""
    )

    normalized = re.sub(r"\s+", " ", text)
    timing = bool(re.search(
        r"available by 4:00 p\.m\. the following business day",
        normalized,
        re.IGNORECASE,
    ))

    opening = amount_after_label(
        table_i_section, ("Treasury General Account (TGA) Opening Balance",)
    )
    closing = amount_after_label(
        table_i_section, ("Treasury General Account (TGA) Closing Balance",)
    )
    if opening is None or closing is None:
        # Legacy Table I uses one account row with [closing, opening] as its
        # first two numeric columns. Parse only that row; adjacent '$' columns
        # need not have whitespace between them in the extracted PDF text.
        legacy_row = re.search(
            r"^\s*(?:Federal Reserve Account|Treasury General Account(?:\s*\(TGA\))?)"
            r"(?!\s+(?:Opening|Closing)\s+Balance)\s+([^\r\n]+)",
            table_i_section,
            re.IGNORECASE | re.MULTILINE,
        )
        numbers = (
            re.findall(r"\d[\d,]*", legacy_row.group(1))
            if legacy_row
            else []
        )
        if len(numbers) >= 2:
            closing = parse_money(numbers[0])
            opening = parse_money(numbers[1])

    values = {
        "opening_usd_millions": opening,
        "closing_usd_millions": closing,
        "deposits_usd_millions": amount_after_label(
            table_i_section, ("Total TGA Deposits (Table II)",)
        ),
        "withdrawals_usd_millions": amount_after_label(
            table_i_section, ("Total TGA Withdrawals (Table II) (-)",)
        ),
    }
    return {
        "statement_date": statement_date,
        "following_business_day_4pm_footnote_present": timing,
        "table_i_values_usd_millions": values,
        "table_i_balance_values_complete": opening is not None and closing is not None,
        "table_i_flow_values_complete": (
            values["deposits_usd_millions"] is not None
            and values["withdrawals_usd_millions"] is not None
        ),
        "table_ii_present": table_ii_any is not None,
        "text_length": len(text),
    }

def inspect_pdf(day: str, source_dir: Path) -> dict:
    url = PDF_BASE + day.replace("-", "") + ".pdf"
    status, body, full_url, content_type = request_bytes(
        url, timeout_seconds=30, max_bytes=MAX_PDF_BYTES
    )
    if status != 200:
        return {"requested_statement_date": day, "http_status": status, "available": False, "url": full_url}
    if not body.startswith(b"%PDF-"):
        return {"requested_statement_date": day, "http_status": status, "available": False,
                "reason": "response is not a PDF", "content_type": content_type, "url": full_url}
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"DailyTreasuryStatement_{day.replace('-', '')}.pdf").write_bytes(body)
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(body))
        text = "\n".join(page.extract_text(extraction_mode="layout") or "" for page in reader.pages)
    except Exception as exc:
        raise RuntimeError(f"Could not inspect official DTS PDF {full_url}: {exc}") from exc
    parsed = parse_pdf_text(text)
    return {
        "requested_statement_date": day,
        "http_status": status,
        "available": True,
        "content_type": content_type,
        "size_bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "url": full_url,
        **parsed,
        "statement_date_matches_requested_filename": parsed["statement_date"] == day,
    }


def compare_pdf_to_api(pdf: dict, summaries_by_date: dict) -> dict:
    day = pdf.get("statement_date")
    summary = summaries_by_date.get(day) if day else None
    values = pdf.get("table_i_values_usd_millions", {})
    if not summary or not pdf.get("table_i_balance_values_complete"):
        return {
            "statement_date": day,
            "api_record_date_match": bool(summary),
            "values_comparable": False,
            "reason": "matching API summary or complete extracted PDF balance values unavailable",
        }
    differences = {
        "opening_usd_millions": values["opening_usd_millions"] - summary["opening_usd_millions"],
        "closing_usd_millions": values["closing_usd_millions"] - summary["closing_usd_millions"],
    }
    if values.get("deposits_usd_millions") is not None and summary.get("table_i_deposits_usd_millions") is not None:
        differences["deposits_usd_millions"] = values["deposits_usd_millions"] - summary["table_i_deposits_usd_millions"]
    if values.get("withdrawals_usd_millions") is not None and summary.get("table_i_withdrawals_usd_millions") is not None:
        differences["withdrawals_usd_millions"] = values["withdrawals_usd_millions"] - summary["table_i_withdrawals_usd_millions"]
    return {
        "statement_date": day,
        "api_record_date_match": True,
        "pdf_minus_api_usd_millions": differences,
        "values_comparable": True,
        "all_values_within_1m": all(abs(value) <= 1.0 for value in differences.values()),
    }


def run_preflight(source_dir: Path) -> dict:
    today = datetime.now(timezone.utc).date()
    windows = {
        "account_label_transition": ("2021-09-27", "2021-10-05"),
        "closing_schema_transition": ("2022-04-14", "2022-04-22"),
        "recent": ((today - timedelta(days=14)).isoformat(), today.isoformat()),
    }
    api_metadata = {
        "operating_cash_balance": dataset_metadata(OCB, source_dir, "ocb"),
        "deposits_withdrawals": dataset_metadata(DW, source_dir, "dw"),
    }
    window_results, all_balance_rows, all_summaries = {}, [], []
    all_reconciliations = []
    for name, (start, end) in windows.items():
        balance = fetch_window(OCB, start, end, 1000, source_dir, f"ocb_{name}")
        detail = fetch_window(DW, start, end, 1000, source_dir, f"dw_{name}")
        balance_info = inspect_balance_rows(balance["rows"]) if balance["rows"] else {
            "summaries": [], "issues": [{"reason": "empty_window"}], "account_type_labels": [],
            "unique_record_dates": 0, "duplicate_rows": 0, "field_names": [],
        }
        detail_info = inspect_detail_rows(detail["rows"]) if detail["rows"] else {
            "totals": {}, "counts": {}, "published_totals": {}, "account_type_labels": [],
            "field_names": [], "duplicate_rows": 0,
        }
        reconciliation = reconcile_table_i_ii(balance_info["summaries"], detail_info)
        all_balance_rows.extend(balance["rows"])
        all_summaries.extend(balance_info["summaries"])
        all_reconciliations.extend(reconciliation)
        window_results[name] = {
            "start": start, "end": end,
            "operating_cash_balance": {key: value for key, value in balance.items() if key != "rows"},
            "deposits_withdrawals": {key: value for key, value in detail.items() if key != "rows"},
            "operating_cash_balance_inspection": balance_info,
            "deposits_withdrawals_inspection": {
                key: value for key, value in detail_info.items() if key not in {"totals", "counts", "published_totals"}
            },
            "table_i_table_ii_reconciliation": reconciliation,
        }

    # Spread the static-PDF comparison across the full published date range.
    archive_sample_dates = [
        "2005-10-03", "2013-10-18", "2015-11-03", "2018-02-12",
        "2019-08-05", "2021-09-30", "2021-10-01", "2022-04-14",
        "2022-04-18", "2024-04-09", "2026-11-25",
    ]
    summaries_by_date = {row["record_date"]: row for row in all_summaries}
    archive_samples = {}
    for day in archive_sample_dates:
        if day in summaries_by_date:
            archive_samples[day] = {"reused_existing_window": True, "api_summary": summaries_by_date[day]}
            continue
        balance = fetch_window(OCB, day, day, 1000, source_dir, f"archive_ocb_{day}")
        detail = fetch_window(DW, day, day, 1000, source_dir, f"archive_dw_{day}")
        balance_info = inspect_balance_rows(balance["rows"]) if balance["rows"] else {"summaries": [], "issues": [{"reason": "empty_window"}]}
        detail_info = inspect_detail_rows(detail["rows"]) if detail["rows"] else {
            "totals": {}, "counts": {}, "published_totals": {}, "account_type_labels": [], "duplicate_rows": 0,
        }
        reconciliation = reconcile_table_i_ii(balance_info["summaries"], detail_info)
        all_balance_rows.extend(balance["rows"])
        all_summaries.extend(balance_info["summaries"])
        all_reconciliations.extend(reconciliation)
        summary = balance_info["summaries"][0] if balance_info["summaries"] else None
        if summary:
            summaries_by_date[day] = summary
        archive_samples[day] = {
            "reused_existing_window": False,
            "operating_cash_balance": {key: value for key, value in balance.items() if key != "rows"},
            "deposits_withdrawals": {key: value for key, value in detail.items() if key != "rows"},
            "api_summary": summary,
            "balance_issues": balance_info.get("issues", []),
            "table_i_table_ii_reconciliation": reconciliation,
        }

    label_transition = check_label_transition(all_balance_rows)
    close_transition = check_close_schema_transition(all_balance_rows)
    recent_start, recent_end = windows["recent"]
    pagination = {
        "operating_cash_balance": pagination_probe(OCB, recent_start, recent_end, source_dir, "ocb"),
        "deposits_withdrawals": pagination_probe(DW, recent_start, recent_end, source_dir, "dw"),
    }

    latest_date = max(summaries_by_date) if summaries_by_date else None
    pdf_dates = list(dict.fromkeys(archive_sample_dates + ([latest_date] if latest_date else [])))
    pdf_checks = [inspect_pdf(day, source_dir) for day in pdf_dates]
    pdf_comparisons = [compare_pdf_to_api(pdf, summaries_by_date) for pdf in pdf_checks]

    identity_ok = bool(all_reconciliations) and all(item.get("reconciles") for item in all_reconciliations)
    pagination_ok = all(item.get("passed") for item in pagination.values())
    pdf_archive_ok = bool(pdf_checks) and sum(
        item.get("available") and item.get("statement_date_matches_requested_filename")
        and item.get("following_business_day_4pm_footnote_present")
        for item in pdf_checks
    ) >= 9
    comparable = [item for item in pdf_comparisons if item.get("values_comparable")]
    pdf_api_ok = len(comparable) >= 6 and all(item.get("all_values_within_1m") for item in comparable)
    record_date_matches = sum(
        item.get("available") and item.get("statement_date_matches_requested_filename")
        and any(summary.get("record_date") == item.get("statement_date") for summary in all_summaries)
        for item in pdf_checks
    )
    nonempty_windows = all(
        window_results[name]["operating_cash_balance"]["row_count"] > 0
        and window_results[name]["deposits_withdrawals"]["row_count"] > 0
        for name in windows
    )
    no_duplicates = all(
        window_results[name]["operating_cash_balance"]["duplicate_rows"] == 0
        and window_results[name]["deposits_withdrawals"]["duplicate_rows"] == 0
        for name in windows
    )
    archive_reconciles = all(
        item.get("reconciles") for item in all_reconciliations
    )
    checks = {
        "all_three_api_windows_nonempty": nonempty_windows,
        "pre_october_2021_federal_reserve_and_post_october_2021_tga_labels_observed": label_transition["passed"],
        "april_2022_closing_balance_field_transition_observed": close_transition["passed"],
        "table_i_balance_change_reconciles_to_table_ii_net_flow": identity_ok,
        "no_exact_duplicate_rows_in_bounded_api_windows": no_duplicates,
        "two_page_pagination_probe_passes_for_both_endpoints": pagination_ok,
        "at_least_nine_of_eleven_dated_pdfs_available_with_statement_date_and_release_footnote": pdf_archive_ok,
        "sampled_pdf_table_i_balances_match_api_within_1m": pdf_api_ok,
        "api_record_date_matches_sampled_pdf_statement_date": record_date_matches == len(pdf_checks),
        "all_bounded_historical_and_transition_cash_flow_reconciliations_pass": archive_reconciles,
    }
    unresolved = [
        "The API record_date matches the statement date in the sampled PDFs, while the data dictionary calls it the date data was published; the PDF footnote says the statement is available by 4:00 p.m. the following business day. Use a conservative next-business-day availability lag; do not use record_date as an intraday publication timestamp.",
        "The official dataset page says published-report copies are drawn from the Treasury Library, Stanford University Libraries and Google Books; this is useful archive provenance but does not guarantee every original first-release vintage is complete or immutable.",
        "Eleven dated PDFs across the 2005-2026 sample do not prove complete daily archive coverage, absence of revisions, or original release status for every observation.",
        "The 4:00 p.m. following-business-day footnote does not explicitly state a timezone or actual publication timestamp; preserve a next-session lag until that is authoritatively clarified.",
    ]
    failed = [name for name, passed in checks.items() if not passed]
    return {
        "task": "Treasury Daily Treasury Statement / TGA source feasibility preflight",
        "candidate_id": "QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "technical_preflight_status": "PASSED" if not failed else "FAILED",
        "source_acceptance_reason": (
            "All bounded API, pagination, schema, cash-flow reconciliation and sampled PDF comparison checks passed; "
            "complete first-release/vintage coverage, historical revision status and the release-time timezone remain unverified."
            if not failed
            else "Technical preflight is not clean; failed checks: " + ", ".join(failed)
            + ". Source remains NOT_ACCEPTED pending correction and a clean rerun; historical vintage and publication-time gates also remain open."
        ),
        "api_endpoints": {"operating_cash_balance": OCB, "deposits_withdrawals": DW},
        "api_dataset_metadata": api_metadata,
        "pdf_url_pattern": PDF_BASE + "YYYYMMDD.pdf",
        "windows": window_results,
        "historical_archive_samples": archive_samples,
        "label_transition": label_transition,
        "closing_balance_schema_transition": close_transition,
        "pagination_probes": pagination,
        "official_pdf_checks": pdf_checks,
        "pdf_api_value_comparisons": pdf_comparisons,
        "publication_timing_assessment": {
            "pdf_sample_count": len(pdf_checks),
            "record_date_matches_pdf_statement_date_count": record_date_matches,
            "pdf_with_following_business_day_4pm_footnote_count": sum(
                bool(item.get("following_business_day_4pm_footnote_present")) for item in pdf_checks
            ),
            "conservative_feature_availability": (
                "No earlier than the Treasury-stated 4:00 p.m. deadline on the following business day; "
                "for US-market forecasting, begin at the next eligible regular market session. "
                "The footnote's timezone is not explicit."
            ),
            "record_date_interpretation": (
                "In the sampled archive, record_date matches the PDF statement date, not an independently observed release timestamp."
            ),
        },
        "vintage_assessment": {
            "sampled_pdf_count": len(pdf_checks),
            "comparable_api_pdf_balance_count": len(comparable),
            "api_pdf_values_within_1m": sum(bool(item.get("all_values_within_1m")) for item in comparable),
            "archive_provenance": (
                "The official dataset page notes that most published-report copies are from the Treasury Library collection "
                "with help from Stanford University Libraries and Google Books."
            ),
            "status": "SAMPLED_ARCHIVE_ONLY; complete daily coverage, original first-release status and revision history remain unverified.",
        },
        "checks": checks,
        "failed_technical_checks": failed,
        "unresolved_acceptance_gates": unresolved,
        "latest_api_record_date_observed": latest_date,
        "limitations": [
            "All API currency values are rounded to the nearest million; reconciliation tolerances are explicitly reported.",
            "The API record_date is retained as supplied; no assumed intraday publication time is applied to a model feature.",
            "The PDF archive is sampled, not exhaustively inventoried.",
            "No model, forecast, backtest, causal claim or trading claim was produced.",
            "Raw API pages and PDFs are retained only in the workflow artifact; Git receives metadata and hashes only.",
        ],
        "next_action": (
            "Establish a complete daily PDF/archive inventory or an authoritative revision/vintage policy, verify the release-time timezone, "
            "then freeze the conservative next-session availability convention. Only after those gates pass should the candidate be preregistered."
        ),
    }

def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-dir", required=True)
    args = parser.parse_args()
    output, source_dir = Path(args.output), Path(args.source_dir)
    try:
        result = run_preflight(source_dir)
    except Exception as exc:
        result = {
            "task": "Treasury Daily Treasury Statement / TGA source feasibility preflight",
            "candidate_id": "QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01",
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "errors": [f"{type(exc).__name__}: {exc}"],
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "failed_technical_checks": result.get("failed_technical_checks", []),
        "errors": result.get("errors", []),
        "output": str(output),
    }, indent=2))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
