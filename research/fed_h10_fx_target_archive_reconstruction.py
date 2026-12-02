#!/usr/bin/env python3
"""Full historical reconstruction and correction audit for the Federal Reserve H.10 FX archive."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

from research.fed_h10_fx_target_source_preflight import (
    ANNOUNCEMENTS_URL,
    parse_release_date,
    H10_BASE,
    fetch_bytes,
    parse_h10_release,
    page_text,
    run_preflight,
)

SOURCE_SCREEN_ID = "QFR-SOURCE-FED-H10-FX-TARGET-PANEL-2026-12-02"
START_MONDAY = date(2018, 11, 26)
END_MONDAY = date(2026, 11, 30)
MAX_WEEKS = 500
MAX_WORKERS = 4
PRIMARY_MIN_CURRENCIES = 18
BOARD_CLOSURE_FEED_URL = "https://www.federalreserve.gov/feeds/datadownload.html"
MONTH_PATTERN = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},\s+\d{4}"
)


class AnnouncementTextParser(HTMLParser):
    """Preserve block boundaries in the official H.10 announcement feed."""

    BLOCK_TAGS = {
        "address", "article", "br", "dd", "div", "dl", "dt", "h1", "h2",
        "h3", "h4", "h5", "h6", "hr", "li", "ol", "p", "section", "td",
        "th", "tr", "ul",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def _parse_month_day_year(value):
    try:
        return datetime.strptime(value, "%B %d, %Y").date()
    except ValueError:
        return None


def parse_announcement_entries(raw):
    parser = AnnouncementTextParser()
    parser.feed(raw.decode("utf-8", errors="replace"))
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    lines = [line for line in lines if line]
    entries = []
    index = 0
    while index < len(lines):
        announcement_date = _parse_month_day_year(lines[index])
        if announcement_date is None:
            index += 1
            continue
        title = lines[index + 1] if index + 1 < len(lines) else ""
        body = []
        cursor = index + 2
        while cursor < len(lines):
            if lines[cursor] == "* * *":
                break
            if _parse_month_day_year(lines[cursor]) is not None:
                break
            body.append(lines[cursor])
            cursor += 1
        entries.append({
            "announcement_date": announcement_date.isoformat(),
            "title": title,
            "body": " ".join(body),
        })
        index = cursor + 1 if cursor < len(lines) and lines[cursor] == "* * *" else cursor
    return entries


def _correction_date(text, fallback):
    patterns = (
        rf"(?:corrected|revised|updated)\s+(?:on|as of)\s+({MONTH_PATTERN})",
        rf"(?:correction|revision)\s+(?:was\s+)?(?:made|issued)\s+(?:on|as of)\s+({MONTH_PATTERN})",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            parsed = _parse_month_day_year(match.group(1))
            if parsed:
                return parsed.isoformat()
    return fallback


def classify_board_closure_notices(entries):
    """Classify official Board-wide closure notices that delay daily/weekly releases."""
    notices = []
    for entry in entries:
        combined = (entry["title"] + " " + entry["body"]).strip()
        low = combined.lower()
        first_reopen = "first business day" in low and "reopen" in low
        covers_weekly = (
            "daily and weekly releases" in low
            or "daily and weekly statistical releases" in low
            or "weekly releases" in low
        )
        if first_reopen and covers_weekly:
            notices.append({
                "announcement_date": entry["announcement_date"],
                "correction_date": entry["announcement_date"],
                "title": entry["title"],
                "body": entry["body"],
                "scope": "PUBLISHING_DELAY",
                "target_panel_relevance": "SCHEDULE_ONLY",
                "notice_type": "BOARD_WIDE_CLOSURE",
                "affected_series": ["H.10"],
            })
    return notices


def classify_h10_notices(entries):
    notices = []
    for entry in entries:
        combined = (entry["title"] + " " + entry["body"]).strip()
        low = combined.lower()
        mentions_h10 = bool(re.search(r"\bh\s*[.]?\s*10\b|\bh10\b", low)) or (
            "foreign exchange rates" in low and ("h.10" in low or "h10" in low)
        )
        is_data_correction = any(word in low for word in (
            "correct", "revision", "revised", "incorrect", "missing data",
        ))
        is_delay = any(word in low for word in (
            "publishing delay", "delayed", "temporarily unavailable",
        ))
        if not mentions_h10 or not (is_data_correction or is_delay):
            continue

        if is_delay and not is_data_correction and (
            "data download program" in low or "ddp" in low
        ):
            scope = "DDP_ONLY"
            relevance = "NOT_ARCHIVED_H10_PAGE"
        elif is_delay and not is_data_correction:
            scope = "PUBLISHING_DELAY"
            relevance = "SCHEDULE_ONLY"
        elif (
            "all currencies" in low
            and any(term in low for term in (
                "h.10 release included incorrect data",
                "data in the h.10 release",
                "in the h.10 table",
            ))
        ) or (
            "all currency series" in low
            and "data download program" not in low
            and "ddp" not in low
        ):
            scope = "ALL_CURRENCIES"
            relevance = "PRIMARY_PANEL_RELEVANT"
        elif "venezuela" in low or "bolivar" in low:
            scope = "VEF_ONLY"
            relevance = "EXCLUDED_VEF_DIAGNOSTIC"
        elif any(term in low for term in (
            "broad index", "afe", "eme", "dollar index", "goods only",
            "major index", "oitp", "nominal/real indexes",
            "nominal and real indexes", "nominal indexes", "real indexes",
        )) and "all currencies" not in low:
            scope = "DOLLAR_INDEX_ONLY"
            relevance = "EXCLUDED_INDEX"
        elif "data download program" in low and (
            "corrected in the data download program" in low
            or "corrected in the ddp" in low
            or "were missing in the data download program" in low
            or "were missing in the ddp" in low
            or "in the data download program to include" in low
            or "h.10 data download program" in low
        ):
            scope = "DDP_ONLY"
            relevance = "NOT_ARCHIVED_H10_PAGE"
        else:
            scope = "H10_SCOPE_UNSPECIFIED"
            relevance = "UNRESOLVED_PRIMARY_PANEL"

        correction_date = _correction_date(combined, entry["announcement_date"])
        notices.append({
            **entry,
            "correction_date": correction_date,
            "scope": scope,
            "target_panel_relevance": relevance,
            "text_sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest(),
        })
    return notices


def _last_update_has_only_excluded_scope_notices(last_update, notices):
    """A later page update is explained only when every same-date notice is non-panel."""
    allowed_scopes = {"DDP_ONLY", "VEF_ONLY", "DOLLAR_INDEX_ONLY"}
    matching = [
        notice for notice in notices
        if notice["correction_date"] == last_update
    ]
    return bool(matching) and all(notice["scope"] in allowed_scopes for notice in matching)


def parse_last_update(raw):
    text = page_text(raw)
    match = re.search(r"Last Update:\s*(" + MONTH_PATTERN + r")", text, flags=re.IGNORECASE)
    if not match:
        return None
    parsed = _parse_month_day_year(match.group(1))
    return parsed.isoformat() if parsed else None


def iter_mondays(start=START_MONDAY, end=END_MONDAY):
    current = start
    while current <= end:
        if current.weekday() != 0:
            raise ValueError("archive schedule start/end must be Mondays")
        yield current
        current += timedelta(days=7)


def _nth_weekday(year, month, weekday, occurrence):
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (occurrence - 1))


def _last_weekday(year, month, weekday):
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed_fixed(year, month, day):
    actual = date(year, month, day)
    if actual.weekday() == 5:
        return actual - timedelta(days=1)
    if actual.weekday() == 6:
        return actual + timedelta(days=1)
    return actual


def federal_holidays(year):
    holidays = {
        _observed_fixed(year, 1, 1),
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _last_weekday(year, 5, 0),
        _observed_fixed(year, 7, 4),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 10, 0, 2),
        _observed_fixed(year, 11, 11),
        _nth_weekday(year, 11, 3, 4),
        _observed_fixed(year, 12, 25),
    }
    if year >= 2021:
        holidays.add(_observed_fixed(year, 6, 19))
    return holidays


def is_federal_holiday(day):
    # New Year’s Day observed on December 31 belongs to the following calendar year.
    return day in federal_holidays(day.year) or day in federal_holidays(day.year + 1)


def _next_business_day(day):
    candidate = day + timedelta(days=1)
    while candidate.weekday() >= 5 or is_federal_holiday(candidate):
        candidate += timedelta(days=1)
    return candidate


def has_h10_delay_notice_for_scheduled_monday(scheduled_monday, notices=()):
    """Only a closure announced on the scheduled day or its preceding day applies."""
    return any(
        notice.get("scope") == "PUBLISHING_DELAY"
        and date.fromisoformat(notice["announcement_date"]) in {
            scheduled_monday - timedelta(days=1),
            scheduled_monday,
        }
        and "H.10" in notice.get("affected_series", ["H.10"])
        for notice in notices
    )


def expected_h10_publication_date(scheduled_monday, notices=()):
    """Infer the first scheduled H.10 publication date, not a later page-update date."""
    if is_federal_holiday(scheduled_monday) or has_h10_delay_notice_for_scheduled_monday(
        scheduled_monday, notices
    ):
        return _next_business_day(scheduled_monday)
    return scheduled_monday


def required_correction_page_dates(notices):
    """Only corrections affecting the bilateral target panel require separate pages."""
    non_panel_scopes = {
        "PUBLISHING_DELAY", "DDP_ONLY", "DOLLAR_INDEX_ONLY", "VEF_ONLY",
    }
    return sorted({
        notice["correction_date"]
        for notice in notices
        if notice["scope"] not in non_panel_scopes
    })


def _fetch_url_with_bounded_retry(url, fetcher):
    for attempt in range(3):
        status, raw, final_url = fetcher(url)
        if status in {200, 404}:
            return status, raw, final_url
        if status == 429 or status >= 500:
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
        raise RuntimeError(f"HTTP {status} while retrieving {url}")
    raise RuntimeError(f"bounded retries exhausted for {url}")


def _fetch_with_bounded_retry(release_date, fetcher):
    url = H10_BASE + release_date.strftime("%Y%m%d") + "/"
    status, raw, final_url = _fetch_url_with_bounded_retry(url, fetcher)
    return status, raw, final_url, url


def fetch_release_page(
    requested_url_date,
    fetcher=fetch_bytes,
    *,
    in_scope_notices=(),
    scheduled_monday=None,
):
    status, raw, final_url, url = _fetch_with_bounded_retry(requested_url_date, fetcher)
    if status == 404:
        return {
            "requested_url_date": requested_url_date.isoformat(),
            "release_date": None,
            "page_header_release_date": None,
            "first_release_date_basis": None,
            "release_date_header_mismatch_resolution": None,
            "found": False,
            "url": url,
            "final_url": final_url,
            "reason": "OFFICIAL_H10_RELEASE_PAGE_NOT_FOUND",
        }

    actual_release_date = parse_release_date(page_text(raw))
    parsed = parse_h10_release(raw, actual_release_date.isoformat())
    last_update = parse_last_update(raw)
    resolved_release_date = actual_release_date
    first_release_date_basis = "PAGE_HEADER_RELEASE_DATE"
    mismatch_resolution = "PAGE_HEADER_USED_AS_RELEASE_DATE"

    if actual_release_date == requested_url_date:
        first_release_date_basis = "ARCHIVE_URL_AND_PAGE_HEADER_AGREE"
        mismatch_resolution = "HEADER_MATCHES_ARCHIVE_URL_DATE"
    elif scheduled_monday is not None:
        expected_reporting_dates = tuple(
            (scheduled_monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
            for offset in range(5)
        )
        expected_first_release_date = expected_h10_publication_date(
            scheduled_monday, in_scope_notices
        )
        bounded_url_date = requested_url_date in {
            scheduled_monday, expected_first_release_date,
        }
        page_matches_expected_week = tuple(parsed["reporting_dates"]) == expected_reporting_dates
        explained_non_panel_header_update = (
            bounded_url_date
            and expected_first_release_date <= actual_release_date
            and page_matches_expected_week
            and last_update == actual_release_date.isoformat()
            and _last_update_has_only_excluded_scope_notices(
                last_update, in_scope_notices
            )
        )
        if explained_non_panel_header_update:
            resolved_release_date = expected_first_release_date
            first_release_date_basis = (
                "OFFICIAL_SCHEDULE_AND_ARCHIVE_URL; PAGE_HEADER_EQUALS_LAST_UPDATE; "
                "SAME_DATE_NOTICES_NON_PANEL"
            )
            mismatch_resolution = (
                "SCHEDULED_RELEASE_DATE_RETAINED_AFTER_NON_PANEL_HEADER_OVERWRITE"
            )
        else:
            mismatch_resolution = "PAGE_HEADER_USED_AS_RELEASE_DATE_UNRESOLVED_URL_MISMATCH"

    return {
        "requested_url_date": requested_url_date.isoformat(),
        "release_date": resolved_release_date.isoformat(),
        "page_header_release_date": actual_release_date.isoformat(),
        "first_release_date_basis": first_release_date_basis,
        "release_date_header_mismatch_resolution": mismatch_resolution,
        "found": True,
        "url": url,
        "final_url": final_url,
        "page_sha256": hashlib.sha256(raw).hexdigest(),
        "last_update": last_update,
        "parsed": parsed,
        "is_weekly": False,
    }


def fetch_week_release_window(scheduled_monday, *, fetcher=fetch_bytes, in_scope_notices=()):
    """Probe Monday, Tuesday and Wednesday, accepting only the exact prior-business-week page."""
    expected_reporting_dates = tuple(
        (scheduled_monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
        for offset in range(5)
    )
    attempts = []
    nonmatching_pages = []
    primary_page = None
    for shift_days in range(3):
        release_date = scheduled_monday + timedelta(days=shift_days)
        page = fetch_release_page(
            release_date,
            fetcher,
            in_scope_notices=in_scope_notices,
            scheduled_monday=scheduled_monday,
        )
        attempt = {
            "requested_url_date": release_date.isoformat(),
            "release_date": page.get("release_date"),
            "page_header_release_date": page.get("page_header_release_date"),
            "first_release_date_basis": page.get("first_release_date_basis"),
            "release_date_header_mismatch_resolution": page.get(
                "release_date_header_mismatch_resolution"
            ),
            "found": bool(page["found"]),
            "url": page["url"],
            "reason": page.get("reason"),
        }
        if not page["found"]:
            attempts.append(attempt)
            continue
        reporting_dates = tuple(page["parsed"]["reporting_dates"])
        actual_release_date = date.fromisoformat(page["release_date"])
        actual_shift_days = (actual_release_date - scheduled_monday).days
        attempt["reporting_dates"] = list(reporting_dates)
        attempt["actual_shift_days"] = actual_shift_days
        if reporting_dates == expected_reporting_dates and 0 <= actual_shift_days <= 2:
            page["is_weekly"] = True
            page["scheduled_monday"] = scheduled_monday.isoformat()
            page["shift_days"] = actual_shift_days
            delay_notice = has_h10_delay_notice_for_scheduled_monday(
                scheduled_monday, in_scope_notices
            )
            if actual_shift_days == 0:
                page["shift_reason"] = "ON_SCHEDULE"
            elif is_federal_holiday(scheduled_monday):
                page["shift_reason"] = "FEDERAL_HOLIDAY"
            elif delay_notice:
                page["shift_reason"] = "ANNOUNCED_DELAY"
            else:
                page["shift_reason"] = "UNEXPLAINED_SHIFT"
            page["attempts"] = attempts + [attempt]
            primary_page = page
            attempts.append(attempt)
            break
        page["is_weekly"] = False
        page["candidate_for_scheduled_monday"] = scheduled_monday.isoformat()
        nonmatching_pages.append(page)
        attempts.append(attempt)
    return primary_page, nonmatching_pages, attempts


def _page_metadata(page):
    parsed = page["parsed"]
    return {
        "release_date": page["release_date"],
        "requested_url_date": page.get("requested_url_date"),
        "page_header_release_date": page.get("page_header_release_date"),
        "first_release_date_basis": page.get("first_release_date_basis"),
        "release_date_header_mismatch_resolution": page.get(
            "release_date_header_mismatch_resolution"
        ),
        "scheduled_monday": page.get("scheduled_monday"),
        "is_weekly": page["is_weekly"],
        "shift_days": page.get("shift_days"),
        "shift_reason": page.get("shift_reason"),
        "url": page["url"],
        "final_url": page["final_url"],
        "last_update": page.get("last_update"),
        "attempts": page.get("attempts", []),
        "last_update_after_release": bool(
            page.get("last_update")
            and page["last_update"] > page["release_date"]
        ),
        "reporting_dates": parsed["reporting_dates"],
        "currency_count": parsed["currency_count"],
        "eligible_currency_count": parsed["eligible_currency_count_excluding_vef"],
        "eligible_currency_codes": parsed["eligible_currency_codes"],
        "complete_eligible_currency_count": parsed["complete_eligible_currency_count"],
        "all_currency_missing_dates": parsed["all_currency_missing_dates"],
        "daily_currency_coverage": parsed["daily_currency_coverage"],
        "unknown_country_rows": parsed["unknown_country_rows"],
        "non_currency_rows": parsed.get("non_currency_rows", []),
        "page_sha256": parsed["page_sha256"],
    }


def _values_for_date(parsed, observation_date):
    index = parsed["reporting_dates"].index(observation_date)
    return {
        code: values["currency_units_per_usd"][index]
        for code, values in parsed["currencies"].items()
    }


def _same_value(left, right):
    if left is None or right is None:
        return left is right
    return abs(float(left) - float(right)) <= 1e-12


def _weekday_range(start, end):
    current = start
    while current <= end:
        if current.weekday() < 5:
            yield current.isoformat()
        current += timedelta(days=1)


def _write_panel(path, first_release, common_codes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow((
            "observation_date", "first_release_date", "currency_code",
            "currency_units_per_usd", "is_nd", "first_release_page_sha256",
        ))
        for observation_date in sorted(first_release):
            record = first_release[observation_date]
            values = record["values"]
            for code in common_codes:
                value = values.get(code)
                writer.writerow((
                    observation_date,
                    record["release_date"],
                    code,
                    "" if value is None else format(float(value), ".15g"),
                    1 if value is None else 0,
                    record["page_sha256"],
                ))
    payload = path.read_bytes()
    return hashlib.sha256(payload).hexdigest(), path.stat().st_size


def _write_corrections(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow((
            "observation_date", "currency_code", "first_release_date",
            "correction_release_date", "first_release_value",
            "corrected_value", "first_release_page_sha256",
            "correction_page_sha256",
        ))
        for row in rows:
            writer.writerow((
                row["observation_date"], row["currency_code"],
                row["first_release_date"], row["correction_release_date"],
                "" if row["first_release_value"] is None else format(float(row["first_release_value"]), ".15g"),
                "" if row["corrected_value"] is None else format(float(row["corrected_value"]), ".15g"),
                row["first_release_page_sha256"], row["correction_page_sha256"],
            ))
    payload = path.read_bytes()
    return hashlib.sha256(payload).hexdigest(), path.stat().st_size


def run_full_archive_preflight(
    *,
    provenance,
    panel_output,
    corrections_output,
    fetcher=fetch_bytes,
    base_preflight=None,
    start_monday=START_MONDAY,
    end_monday=END_MONDAY,
    as_of_date=None,
    max_workers=MAX_WORKERS,
):
    result = {
        "task": "FED_H10_FX_TARGET_PANEL_SOURCE_PREFLIGHT",
        "execution_status": "STARTED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_evidence_tier": "PROVISIONAL",
        "provenance": provenance,
        "archive_range": {
            "start_scheduled_monday": start_monday.isoformat(),
            "end_scheduled_monday": end_monday.isoformat(),
        },
        "errors": [],
    }
    try:
        if base_preflight is None:
            base_preflight = run_preflight(provenance=provenance, fetcher=fetcher)
        if base_preflight.get("execution_status") != "COMPLETED":
            result["execution_status"] = "ERROR"
            result["errors"].append("bounded H.10 sample/documentation preflight did not complete")
            result["bounded_sample_preflight"] = base_preflight
            return result
        result["release_policy"] = base_preflight.get("release_policy", {})
        result["sample_release_dates"] = base_preflight.get("sample_release_dates", [])
        result["sample_acceptance_checks"] = base_preflight.get("acceptance_checks", {})
        result["correction_pair"] = base_preflight.get("correction_pair", {})
        result["bounded_sample_preflight"] = {
            "execution_status": base_preflight.get("execution_status"),
            "source_evidence_tier": base_preflight.get("source_evidence_tier"),
            "acceptance_checks": base_preflight.get("acceptance_checks", {}),
            "sample_releases": [
                {
                    "release_date": item.get("release_date"),
                    "page_sha256": item.get("page_sha256"),
                    "currency_count": item.get("currency_count"),
                    "complete_eligible_currency_count": item.get("complete_eligible_currency_count"),
                    "reporting_dates": item.get("reporting_dates"),
                }
                for item in base_preflight.get("sample_releases", [])
            ],
        }

        as_of_date = as_of_date or date.today()
        if as_of_date < end_monday:
            raise ValueError("archive end date is later than the declared retrieval as-of date")
        release_date_lookahead_end = min(end_monday + timedelta(days=7), as_of_date)
        result["archive_range"]["release_date_lookahead_end"] = release_date_lookahead_end.isoformat()
        result["retrieval_as_of_date"] = as_of_date.isoformat()

        monday_dates = list(iter_mondays(start_monday, end_monday))
        expected_week_map = {}
        for monday in monday_dates:
            reporting_week = tuple(
                (monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
                for offset in range(5)
            )
            expected_week_map[reporting_week] = monday
        expected_observation_dates = {
            (start_monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
            for offset in range((end_monday - start_monday).days + 5)
            if (start_monday - timedelta(days=7) + timedelta(days=offset)).weekday() < 5
            and (start_monday - timedelta(days=7) + timedelta(days=offset)) <= (end_monday - timedelta(days=3))
        }
        first_observation_date = min(expected_observation_dates)
        last_observation_date = max(expected_observation_dates)

        feed_status, feed_raw, feed_final = _fetch_url_with_bounded_retry(
            ANNOUNCEMENTS_URL, fetcher
        )
        if feed_status != 200:
            raise RuntimeError(f"H.10 announcements feed returned HTTP {feed_status}")
        board_status, board_raw, board_final = _fetch_url_with_bounded_retry(
            BOARD_CLOSURE_FEED_URL, fetcher
        )
        if board_status != 200:
            raise RuntimeError(f"Federal Reserve Board-wide announcements feed returned HTTP {board_status}")
        h10_entries = parse_announcement_entries(feed_raw)
        board_entries = parse_announcement_entries(board_raw)
        notices = classify_h10_notices(h10_entries) + classify_board_closure_notices(board_entries)
        scope_start = start_monday
        scope_end = release_date_lookahead_end
        for notice in notices:
            correction_day = date.fromisoformat(notice["correction_date"])
            notice["in_archive_scope"] = scope_start <= correction_day <= scope_end
        in_scope_notices = [notice for notice in notices if notice["in_archive_scope"]]
        result["correction_notices"] = notices
        result["announcements_feed"] = {
            "h10": {
                "url": ANNOUNCEMENTS_URL,
                "final_url": feed_final,
                "page_sha256": hashlib.sha256(feed_raw).hexdigest(),
                "parsed_entry_count": len(h10_entries),
                "h10_correction_or_delay_notice_count": len(classify_h10_notices(h10_entries)),
            },
            "board_wide": {
                "url": BOARD_CLOSURE_FEED_URL,
                "final_url": board_final,
                "page_sha256": hashlib.sha256(board_raw).hexdigest(),
                "parsed_entry_count": len(board_entries),
                "closure_notice_count": len(classify_board_closure_notices(board_entries)),
            },
            "in_archive_scope_notice_count": len(in_scope_notices),
        }

        def probe_week(monday):
            primary, nonmatching, attempts = fetch_week_release_window(
                monday,
                fetcher=fetcher,
                in_scope_notices=in_scope_notices,
            )
            reporting_dates = tuple(
                (monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
                for offset in range(5)
            )
            return {
                "scheduled_monday": monday.isoformat(),
                "expected_reporting_dates": list(reporting_dates),
                "primary_release_date": primary["release_date"] if primary else None,
                "shift_days": primary.get("shift_days") if primary else None,
                "shift_reason": primary.get("shift_reason") if primary else None,
                "attempts": attempts,
                "primary_page": primary,
                "nonmatching_pages": nonmatching,
            }

        probe_results = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(probe_week, monday): monday for monday in monday_dates}
            for future in as_completed(futures):
                probe_results.append(future.result())
        probe_results.sort(key=lambda item: item["scheduled_monday"])

        pages_by_release_date = {}
        for probe in probe_results:
            for page in probe["nonmatching_pages"]:
                pages_by_release_date[page["release_date"]] = page
            if probe["primary_page"]:
                pages_by_release_date[probe["primary_page"]["release_date"]] = probe["primary_page"]

        correction_dates = required_correction_page_dates(in_scope_notices)
        missing_announced_correction_pages = []
        for correction_date_text in correction_dates:
            if correction_date_text in pages_by_release_date:
                continue
            correction_date = date.fromisoformat(correction_date_text)
            correction_page = fetch_release_page(
                correction_date,
                fetcher,
                in_scope_notices=in_scope_notices,
            )
            if correction_page["found"]:
                correction_page["is_weekly"] = False
                correction_page["is_announced_correction"] = True
                pages_by_release_date[correction_date_text] = correction_page
            else:
                missing_announced_correction_pages.append({
                    "release_date": correction_date_text,
                    "url": correction_page["url"],
                    "reason": correction_page["reason"],
                })

        pages = sorted(pages_by_release_date.values(), key=lambda item: item["release_date"])
        found_pages = pages
        result["missing_announced_correction_pages"] = missing_announced_correction_pages
        result["release_pages_fetched"] = len(found_pages)
        probe_digest_payload = json.dumps({
            "h10_announcements_sha256": hashlib.sha256(feed_raw).hexdigest(),
            "board_announcements_sha256": hashlib.sha256(board_raw).hexdigest(),
            "weekly_probes": [
                {
                    "scheduled_monday": item["scheduled_monday"],
                    "attempts": item["attempts"],
                    "primary_release_date": item["primary_release_date"],
                }
                for item in probe_results
            ],
            "release_pages": [
                {
                    "requested_url_date": page.get("requested_url_date"),
                    "release_date": page["release_date"],
                    "page_header_release_date": page.get("page_header_release_date"),
                    "first_release_date_basis": page.get("first_release_date_basis"),
                    "release_date_header_mismatch_resolution": page.get(
                        "release_date_header_mismatch_resolution"
                    ),
                    "page_sha256": page["page_sha256"],
                }
                for page in pages
            ],
        }, sort_keys=True, separators=(",", ":")).encode("utf-8")
        result["release_page_probe"] = {
            "source": "OFFICIAL_FEDERAL_RESERVE_H10_RELEASE_PAGES_AND_ANNOUNCEMENTS",
            "candidate_window": ["scheduled_monday_url", "tuesday_url", "wednesday_url"],
            "scheduled_week_count": len(monday_dates),
            "weekly_probe_count": len(probe_results),
            "candidate_attempt_count": sum(len(item["attempts"]) for item in probe_results),
            "found_release_page_count": len(found_pages),
            "found_release_dates": [page["release_date"] for page in pages],
            "page_header_mismatches": [
                {
                    "requested_url_date": page.get("requested_url_date"),
                    "resolved_first_release_date": page["release_date"],
                    "page_header_release_date": page.get("page_header_release_date"),
                    "resolution": page.get("release_date_header_mismatch_resolution"),
                }
                for page in pages
                if page.get("page_header_release_date") != page["release_date"]
            ],
            "announced_correction_dates": correction_dates,
            "missing_announced_correction_pages": missing_announced_correction_pages,
            "page_sha256": hashlib.sha256(probe_digest_payload).hexdigest(),
        }

        pages_by_reporting_week = defaultdict(list)
        unmatched_release_pages = []
        out_of_scope_release_pages = []
        for page in found_pages:
            reporting_dates = page["parsed"]["reporting_dates"]
            reporting_key = tuple(reporting_dates)
            if reporting_key in expected_week_map:
                pages_by_reporting_week[reporting_key].append(page)
                continue
            if max(reporting_dates) < first_observation_date or min(reporting_dates) > last_observation_date:
                page["scope"] = "OUT_OF_SCOPE_REPORTING_WEEK"
                out_of_scope_release_pages.append(page)
            else:
                page["scope"] = "UNMATCHED_REPORTING_WEEK"
                unmatched_release_pages.append(page)

        weekly_pages = []
        correction_pages = []
        missing_week_mondays = []
        shifted_release_weeks = []
        unexplained_shifts = []
        for reporting_key, scheduled_monday in expected_week_map.items():
            group = sorted(
                pages_by_reporting_week.get(reporting_key, []),
                key=lambda item: item["release_date"],
            )
            if not group:
                missing_week_mondays.append(scheduled_monday.isoformat())
                continue
            first_page = group[0]
            first_page["is_weekly"] = True
            first_page["scheduled_monday"] = scheduled_monday.isoformat()
            first_page["shift_days"] = (
                date.fromisoformat(first_page["release_date"]) - scheduled_monday
            ).days
            delay_notice = has_h10_delay_notice_for_scheduled_monday(
                scheduled_monday, in_scope_notices
            )
            if first_page["shift_days"] == 0:
                first_page["shift_reason"] = "ON_SCHEDULE"
            elif is_federal_holiday(scheduled_monday):
                first_page["shift_reason"] = "FEDERAL_HOLIDAY"
            elif delay_notice:
                first_page["shift_reason"] = "ANNOUNCED_DELAY"
            else:
                first_page["shift_reason"] = "UNEXPLAINED_SHIFT"
            if first_page["shift_days"] != 0:
                shift = {
                    "scheduled_monday": scheduled_monday.isoformat(),
                    "release_date": first_page["release_date"],
                    "shift_days": first_page["shift_days"],
                    "reason": first_page["shift_reason"],
                }
                shifted_release_weeks.append(shift)
                if first_page["shift_reason"] == "UNEXPLAINED_SHIFT":
                    unexplained_shifts.append(shift)
            weekly_pages.append(first_page)
            for correction_page in group[1:]:
                correction_page["is_weekly"] = False
                correction_page["scheduled_monday"] = scheduled_monday.isoformat()
                correction_page["shift_days"] = None
                correction_page["shift_reason"] = "CORRECTION_OR_REPOST_FOR_EXISTING_REPORTING_WEEK"
                correction_page["correction_of_scheduled_monday"] = scheduled_monday.isoformat()
                correction_pages.append(correction_page)

        all_pages = sorted(
            weekly_pages + correction_pages,
            key=lambda item: item["release_date"],
        )
        weekly_metadata = [_page_metadata(page) for page in weekly_pages]
        correction_metadata = [_page_metadata(page) for page in correction_pages]
        unmatched_metadata = [_page_metadata(page) for page in unmatched_release_pages]
        out_of_scope_metadata = [_page_metadata(page) for page in out_of_scope_release_pages]
        result["expected_week_count"] = len(monday_dates)
        result["found_week_count"] = len(weekly_pages)
        result["missing_week_mondays"] = missing_week_mondays
        result["shifted_release_weeks"] = shifted_release_weeks
        result["weekly_pages"] = weekly_metadata
        result["special_correction_pages"] = correction_metadata
        result["unmatched_release_pages"] = unmatched_metadata
        result["out_of_scope_release_pages"] = out_of_scope_metadata
        result["unclassified_off_schedule_pages"] = unmatched_metadata

        overlaps = []
        first_release_map = {}
        for page in all_pages:
            parsed = page["parsed"]
            release_date = page["release_date"]
            for observation_date in parsed["reporting_dates"]:
                if observation_date not in expected_observation_dates:
                    continue
                values = _values_for_date(parsed, observation_date)
                if observation_date in first_release_map:
                    original = first_release_map[observation_date]
                    changed = []
                    for code in sorted(set(original["values"]) | set(values)):
                        if not _same_value(values.get(code), original["values"].get(code)):
                            changed.append(code)
                    overlaps.append({
                        "observation_date": observation_date,
                        "first_release_date": original["release_date"],
                        "later_release_date": release_date,
                        "later_page_is_weekly": bool(page["is_weekly"]),
                        "changed_currency_count": len(changed),
                        "changed_currency_codes": sorted(changed),
                    })
                else:
                    first_release_map[observation_date] = {
                        "release_date": release_date,
                        "page_sha256": page.get("page_sha256", parsed["page_sha256"]),
                        "values": values,
                    }
        weekly_overlap_events = [
            item for item in overlaps if item["later_page_is_weekly"]
        ]
        result["overlap_events"] = overlaps
        result["weekly_overlap_events"] = weekly_overlap_events

        correction_rows = []
        page_by_release_date = {page["release_date"]: page for page in all_pages}
        preserved_primary_corrections = []
        for notice in in_scope_notices:
            if notice["target_panel_relevance"] != "PRIMARY_PANEL_RELEVANT":
                continue
            correction_date = notice["correction_date"]
            matching_pages = [
                page for page in correction_pages
                if page["release_date"] == correction_date
            ]
            related = [
                item for item in overlaps
                if item["later_release_date"] == correction_date
            ]
            changed_related = [
                item for item in related if item["changed_currency_count"] > 0
            ]
            changed_codes = sorted({
                code for item in changed_related for code in item["changed_currency_codes"]
            })
            if matching_pages and changed_related:
                preserved_primary_corrections.append({
                    "correction_date": correction_date,
                    "changed_observation_dates": sorted({
                        item["observation_date"] for item in changed_related
                    }),
                    "changed_currency_count": len(changed_codes),
                    "changed_currency_codes": changed_codes,
                    "page_sha256": matching_pages[0]["parsed"]["page_sha256"],
                })
        for item in overlaps:
            if item["changed_currency_count"] == 0:
                continue
            original = first_release_map[item["observation_date"]]
            later_page = page_by_release_date[item["later_release_date"]]
            corrected_values = _values_for_date(later_page["parsed"], item["observation_date"])
            for code in item["changed_currency_codes"]:
                correction_rows.append({
                    "observation_date": item["observation_date"],
                    "currency_code": code,
                    "first_release_date": item["first_release_date"],
                    "correction_release_date": item["later_release_date"],
                    "first_release_value": original["values"].get(code),
                    "corrected_value": corrected_values.get(code),
                    "first_release_page_sha256": original["page_sha256"],
                    "correction_page_sha256": later_page["parsed"]["page_sha256"],
                })

        unexplained_overlaps = [
            item for item in overlaps
            if any(code != "VEF" for code in item["changed_currency_codes"])
            and not any(
                notice["correction_date"] == item["later_release_date"]
                and notice["target_panel_relevance"] in {
                    "PRIMARY_PANEL_RELEVANT", "EXCLUDED_VEF_DIAGNOSTIC",
                    "UNRESOLVED_PRIMARY_PANEL",
                }
                for notice in in_scope_notices
            )
        ]
        unclassified_vef_diagnostic_overlaps = [
            item for item in overlaps
            if item["changed_currency_codes"]
            and set(item["changed_currency_codes"]) <= {"VEF"}
            and not any(
                notice["correction_date"] == item["later_release_date"]
                and notice["target_panel_relevance"] == "EXCLUDED_VEF_DIAGNOSTIC"
                for notice in in_scope_notices
            )
        ]
        unresolved_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "UNRESOLVED_PRIMARY_PANEL"
        ]
        relevant_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "PRIMARY_PANEL_RELEVANT"
        ]

        last_update_after_release = [
            page["release_date"]
            for page in weekly_metadata
            if page["last_update_after_release"]
        ]
        page_header_mismatches = [
            item for item in weekly_metadata
            if item.get("page_header_release_date") != item["release_date"]
        ]
        unexplained_page_header_mismatches = [
            item for item in page_header_mismatches
            if not (
                item.get("release_date_header_mismatch_resolution")
                == "SCHEDULED_RELEASE_DATE_RETAINED_AFTER_NON_PANEL_HEADER_OVERWRITE"
                and item.get("page_header_release_date") == item.get("last_update")
                and _last_update_has_only_excluded_scope_notices(
                    item.get("last_update"), in_scope_notices
                )
            )
        ]
        unresolved_last_updates = [
            item for item in weekly_metadata
            if not item["last_update"] or (
                item["last_update_after_release"]
                and not _last_update_has_only_excluded_scope_notices(
                    item["last_update"], in_scope_notices
                )
            )
        ]
        unresolved_correction_page_updates = [
            page["release_date"] for page in correction_metadata
            if not page["last_update"] or page["last_update_after_release"]
        ]
        in_scope_pages = weekly_pages + correction_pages + unmatched_release_pages
        unknown_rows = sorted({
            country
            for page in in_scope_pages
            for country in page["parsed"]["unknown_country_rows"]
        })
        non_currency_rows = sorted({
            row
            for page in in_scope_pages
            for row in page["parsed"].get("non_currency_rows", [])
        })
        result["unknown_country_rows"] = unknown_rows
        result["non_currency_rows"] = non_currency_rows
        common_codes = sorted(
            set.intersection(*[
                set(page["parsed"]["eligible_currency_codes"])
                for page in weekly_pages
            ])
        ) if weekly_pages else []
        all_observation_dates = sorted(first_release_map)
        expected_weekdays = []
        cursor = start_monday - timedelta(days=7)
        final_observation_day = end_monday - timedelta(days=3)
        while cursor <= final_observation_day:
            if cursor.weekday() < 5:
                expected_weekdays.append(cursor.isoformat())
            cursor += timedelta(days=1)
        missing_observation_dates = sorted(set(expected_weekdays) - set(all_observation_dates))
        all_nd_dates = []
        below_minimum_dates = []
        daily_rows = []
        for observation_date in all_observation_dates:
            values = first_release_map[observation_date]["values"]
            available = sum(values.get(code) is not None for code in common_codes)
            all_nd = available == 0
            if all_nd:
                all_nd_dates.append(observation_date)
            elif available < PRIMARY_MIN_CURRENCIES:
                below_minimum_dates.append({
                    "observation_date": observation_date,
                    "available_eligible_currency_count": available,
                })
            daily_rows.append({
                "observation_date": observation_date,
                "available_eligible_currency_count": available,
                "all_eligible_currencies_nd": all_nd,
                "first_release_date": first_release_map[observation_date]["release_date"],
                "first_release_page_sha256": first_release_map[observation_date]["page_sha256"],
            })
        unexplained_all_nd_dates = [
            observation_date for observation_date in all_nd_dates
            if not is_federal_holiday(date.fromisoformat(observation_date))
        ]
        result["daily_coverage"] = {
            "expected_weekday_count": len(expected_weekdays),
            "observed_date_count": len(all_observation_dates),
            "missing_weekday_dates": missing_observation_dates,
            "common_eligible_currency_count": len(common_codes),
            "common_eligible_currency_codes": common_codes,
            "all_currency_nd_dates": all_nd_dates,
            "all_currency_nd_dates_not_federal_holidays": unexplained_all_nd_dates,
            "dates_below_18_available_eligible_currencies": below_minimum_dates,
            "daily_rows": daily_rows,
        }
        result["correction_reconciliation"] = {
            "h10_correction_or_delay_notice_count": len(notices),
            "in_archive_scope_notice_count": len(in_scope_notices),
            "primary_panel_relevant_notice_count": len(relevant_notices),
            "unresolved_primary_panel_notice_count": len(unresolved_notices),
            "excluded_vef_notice_count": sum(n["scope"] == "VEF_ONLY" for n in in_scope_notices),
            "excluded_index_notice_count": sum(n["scope"] == "DOLLAR_INDEX_ONLY" for n in in_scope_notices),
            "ddp_only_notice_count": sum(n["scope"] == "DDP_ONLY" for n in in_scope_notices),
            "correction_page_count": len(correction_pages),
            "changed_observation_count": len({(item["observation_date"], item["later_release_date"]) for item in overlaps if item["changed_currency_count"]}),
            "changed_currency_value_count": len(correction_rows),
            "preserved_primary_corrections": preserved_primary_corrections,
            "unexplained_changed_overlaps": unexplained_overlaps,
            "unclassified_vef_diagnostic_overlaps": unclassified_vef_diagnostic_overlaps,
            "pages_with_last_update_after_release": last_update_after_release,
            "page_header_mismatch_count": len(page_header_mismatches),
            "page_header_mismatches": [
                {
                    "requested_url_date": item.get("requested_url_date"),
                    "resolved_first_release_date": item["release_date"],
                    "page_header_release_date": item.get("page_header_release_date"),
                    "last_update": item.get("last_update"),
                    "resolution": item.get("release_date_header_mismatch_resolution"),
                }
                for item in page_header_mismatches
            ],
            "unexplained_page_header_mismatches": [
                item["release_date"] for item in unexplained_page_header_mismatches
            ],
            "pages_missing_last_update": [
                item["release_date"] for item in weekly_metadata if not item["last_update"]
            ],
            "unresolved_first_vintage_pages": [
                item["release_date"] for item in unresolved_last_updates
            ],
            "unresolved_correction_page_updates": unresolved_correction_page_updates,
            "unclassified_release_pages": unmatched_metadata,
        }

        panel_hash = _write_panel(panel_output, first_release_map, common_codes)
        corrections_hash = _write_corrections(corrections_output, correction_rows)
        result["panel_output"] = {
            "path": str(panel_output),
            "sha256": panel_hash,
            "row_count": len(all_observation_dates) * len(common_codes),
        }
        result["corrections_output"] = {
            "path": str(corrections_output),
            "sha256": corrections_hash,
            "row_count": len(correction_rows),
        }
        result["acceptance_checks"] = {
            "official_release_policy_verified": bool(
                base_preflight.get("release_policy", {}).get("checks")
                and all(base_preflight["release_policy"]["checks"].values())
            ),
            "bounded_sample_pages_verified": bool(
                base_preflight.get("acceptance_checks")
                and all(base_preflight["acceptance_checks"].values())
            ),
            "bounded_weekday_release_probe_complete": (
                len(probe_results) == len(monday_dates)
                and all(1 <= len(item["attempts"]) <= 3 for item in probe_results)
            ),
            "all_primary_or_unresolved_correction_pages_retrieved": not missing_announced_correction_pages,
            "all_expected_weekly_release_pages_found": (
                len(weekly_pages) == len(monday_dates) and not missing_week_mondays
            ),
            "weekly_release_dates_unique": (
                len({item["release_date"] for item in weekly_pages}) == len(weekly_pages)
            ),
            "weekly_release_pages_do_not_overlap": not weekly_overlap_events,
            "no_unmatched_release_pages_overlapping_target_range": not unmatched_release_pages,
            "all_shifted_releases_explained": not unexplained_shifts,
            "weekday_observation_coverage_complete": not missing_observation_dates,
            "at_least_18_common_eligible_currencies": len(common_codes) >= PRIMARY_MIN_CURRENCIES,
            "no_unmapped_country_rows": not unknown_rows,
            "all_nonholiday_days_have_at_least_18_eligible_rates": not below_minimum_dates,
            "all_currency_nd_dates_explained_as_federal_holidays": not unexplained_all_nd_dates,
            "all_primary_corrections_preserved": len(preserved_primary_corrections) == len(relevant_notices),
            "no_unresolved_primary_correction_scope": not unresolved_notices,
            "no_unexplained_page_overlaps": not unexplained_overlaps,
            "first_vintage_bilateral_panel_unmodified_after_release": not unresolved_last_updates,
            "all_release_header_mismatches_explained": not unexplained_page_header_mismatches,
            "correction_pages_have_consistent_last_update": not unresolved_correction_page_updates,
        }
        result["source_acceptance"] = (
            "ACCEPTED_FOR_TARGET_CONSTRUCTION"
            if all(result["acceptance_checks"].values())
            else "NOT_ACCEPTED"
        )
        result["source_evidence_tier"] = (
            "VERIFIED_FIRST_RELEASE_ARCHIVE"
            if result["source_acceptance"] == "ACCEPTED_FOR_TARGET_CONSTRUCTION"
            else "PROVISIONAL_FIRST_RELEASE_ARCHIVE"
        )
        result["first_vintage_integrity"] = (
            "PRESERVED_WITH_SEPARATE_CORRECTION_PAGES"
            if (
                not unresolved_last_updates
                and not unresolved_correction_page_updates
                and not unresolved_notices
                and not unexplained_overlaps
                and not missing_announced_correction_pages
                and not unexplained_page_header_mismatches
                and len(preserved_primary_corrections) == len(relevant_notices)
            )
            else "UNRESOLVED"
        )
        result["execution_status"] = "COMPLETED"
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["errors"].append(str(exc))
    return result

def main():
    parser = __import__("argparse").ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--panel-output", type=Path, required=True)
    parser.add_argument("--corrections-output", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    result = run_full_archive_preflight(
        provenance=provenance,
        panel_output=args.panel_output,
        corrections_output=args.corrections_output,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result["execution_status"],
        "source_acceptance": result["source_acceptance"],
        "source_evidence_tier": result["source_evidence_tier"],
        "expected_week_count": result.get("expected_week_count", 0),
        "found_week_count": result.get("found_week_count", 0),
        "missing_week_count": len(result.get("missing_week_mondays", [])),
        "observation_dates": result.get("daily_coverage", {}).get("observed_date_count"),
        "common_currency_count": len(result.get("common_eligible_currency_codes", [])),
        "correction_notice_count": len(result.get("correction_notices", [])),
        "first_vintage_integrity": result.get("first_vintage_integrity", "UNRESOLVED"),
        "errors": result["errors"],
    }, sort_keys=True))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
