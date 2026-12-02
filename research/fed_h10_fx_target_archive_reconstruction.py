#!/usr/bin/env python3
"""Full historical reconstruction and correction audit for the Federal Reserve H.10 FX archive."""
from __future__ import annotations

import calendar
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
    H10_BASE,
    RELEASE_DATES_URL,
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


class ReleaseCalendarParser(HTMLParser):
    """Extract actual release dates from the official H.10 release-date index."""

    HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current_year = None
        self.heading_parts = None
        self.row_cells = None
        self.cell_parts = None
        self.dates = set()

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.HEADING_TAGS:
            self.heading_parts = []
        elif tag == "tr":
            self.row_cells = []
        elif tag in {"td", "th"} and self.row_cells is not None:
            self.cell_parts = []

    def handle_data(self, data):
        if self.heading_parts is not None:
            self.heading_parts.append(data)
        if self.cell_parts is not None:
            self.cell_parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.cell_parts is not None:
            self.row_cells.append(" ".join("".join(self.cell_parts).split()))
            self.cell_parts = None
        elif tag == "tr" and self.row_cells is not None:
            self._consume_row(self.row_cells)
            self.row_cells = None
        elif tag in self.HEADING_TAGS and self.heading_parts is not None:
            heading = " ".join("".join(self.heading_parts).split())
            if re.fullmatch(r"20\d{2}", heading):
                self.current_year = int(heading)
            self.heading_parts = None

    def _consume_row(self, cells):
        if not cells:
            return
        if len(cells) == 1 and re.fullmatch(r"20\d{2}", cells[0]):
            self.current_year = int(cells[0])
            return
        month_name = cells[0].strip().capitalize()
        month = next(
            (index for index, name in enumerate(calendar.month_name) if name == month_name),
            None,
        )
        if month is None or self.current_year is None:
            return
        for cell in cells[1:]:
            match = re.match(r"^\s*(\d{1,2})\s*\*?\s*$", cell)
            if not match:
                continue
            day = int(match.group(1))
            try:
                self.dates.add(date(self.current_year, month, day))
            except ValueError:
                continue


def _parse_release_calendar_fallback(raw):
    text = page_text(raw)
    marker = text.find("On Mondays at 4:15 p.m.")
    if marker < 0:
        marker = text.find("Release Dates")
    if marker >= 0:
        text = text[marker:]
    tokens = re.findall(r"[A-Za-z]+|\d{1,4}\*?", text)
    dates = set()
    current_year = None
    current_month = None
    started = False
    month_map = {
        name: index for index, name in enumerate(calendar.month_name) if name
    }
    for token in tokens:
        if re.fullmatch(r"20\d{2}", token):
            current_year = int(token)
            started = True
            current_month = None
            continue
        if not started:
            continue
        if token in month_map:
            current_month = month_map[token]
            continue
        if current_year is None or current_month is None:
            continue
        match = re.fullmatch(r"(\d{1,2})\*?", token)
        if not match:
            continue
        try:
            dates.add(date(current_year, current_month, int(match.group(1))))
        except ValueError:
            continue
    return dates


def parse_release_calendar(raw):
    parser = ReleaseCalendarParser()
    parser.feed(raw.decode("utf-8", errors="replace"))
    dates = set(parser.dates)
    if len(dates) < 100:
        dates = _parse_release_calendar_fallback(raw)
    if not dates:
        raise ValueError("official H.10 release-date calendar yielded no dates")
    return sorted(dates)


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
    return day in federal_holidays(day.year) or day in federal_holidays(day.year - 1)


def _fetch_page(release_date, fetcher):
    url = H10_BASE + release_date.strftime("%Y%m%d") + "/"
    status, raw, final_url = fetcher(url)
    return status, raw, final_url, url


def fetch_week(monday, fetcher=fetch_bytes):
    attempts = []
    for offset in range(3):
        candidate = monday + timedelta(days=offset)
        url = H10_BASE + candidate.strftime("%Y%m%d") + "/"
        for attempt in range(3):
            status, raw, final_url = fetcher(url)
            if status in {200, 404}:
                break
            if (status == 429 or status >= 500) and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"H.10 HTTP {status} while probing {url}")
        attempts.append({"date": candidate.isoformat(), "status": status, "url": url})
        if status == 200:
            parsed = parse_h10_release(raw, candidate.isoformat())
            expected_reporting_dates = [
                (monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
                for offset in range(5)
            ]
            if parsed["reporting_dates"] != expected_reporting_dates:
                attempts[-1]["reason"] = "REPORTING_WEEK_MISMATCH"
                attempts[-1]["observed_reporting_dates"] = parsed["reporting_dates"]
                attempts[-1]["page_sha256"] = parsed["page_sha256"]
                continue
            return {
                "scheduled_monday": monday.isoformat(),
                "release_date": candidate.isoformat(),
                "shift_days": offset,
                "shift_reason": (
                    "ON_SCHEDULE" if offset == 0 else
                    "FEDERAL_HOLIDAY" if offset == 1 and is_federal_holiday(monday) else
                    "ANNOUNCED_OR_UNVERIFIED_DELAY"
                ),
                "url": url,
                "final_url": final_url,
                "last_update": parse_last_update(raw),
                "parsed": parsed,
                "attempts": attempts,
                "is_weekly": True,
            }
        if status != 404:
            raise RuntimeError(f"H.10 HTTP {status} while probing {url}")
    return {
        "scheduled_monday": monday.isoformat(),
        "release_date": None,
        "shift_days": None,
        "shift_reason": "MISSING",
        "attempts": attempts,
        "is_weekly": True,
    }


def _fetch_with_bounded_retry(release_date, fetcher):
    for attempt in range(3):
        status, raw, final_url, url = _fetch_page(release_date, fetcher)
        if status == 200 or status == 404:
            return status, raw, final_url, url
        if status == 429 or status >= 500:
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
        raise RuntimeError(f"H.10 HTTP {status} while retrieving correction candidate {url}")
    raise RuntimeError(f"bounded retries exhausted for H.10 correction candidate {release_date}")


def _page_metadata(page):
    parsed = page["parsed"]
    return {
        "release_date": page["release_date"],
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
    provenance=None,
    panel_output=Path("h10-first-release-panel.csv.gz"),
    corrections_output=Path("h10-corrections.csv.gz"),
    fetcher=fetch_bytes,
    base_preflight=None,
    start_monday=START_MONDAY,
    end_monday=END_MONDAY,
    max_workers=MAX_WORKERS,
):
    provenance = provenance or {}
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_evidence_tier": "PROVISIONAL",
        "archive_reconstruction_status": "NOT_RUN",
        "provenance": provenance,
        "archive_range": {
            "first_scheduled_monday": start_monday.isoformat(),
            "last_scheduled_monday": end_monday.isoformat(),
        },
        "expected_week_count": 0,
        "found_week_count": 0,
        "missing_week_mondays": [],
        "shifted_release_weeks": [],
        "weekly_pages": [],
        "special_correction_pages": [],
        "correction_notices": [],
        "overlap_events": [],
        "first_vintage_integrity": "UNRESOLVED",
        "daily_coverage": {},
        "common_eligible_currency_codes": [],
        "panel_artifact": {},
        "corrections_artifact": {},
        "acceptance_checks": {},
        "limitations": [
            "H.10 observations are noon buying reference rates, not executable market quotes or market closes.",
            "The archive reconstruction uses archived weekly release pages and separately preserves overlapping correction releases.",
            "A release page with Last Update later than its Release Date may have been modified after first publication; original values cannot be inferred without an independent vintage.",
            "CFTC publication-date alignment is not reconstructed by this H.10-only task; use the actual CFTC first-publication timestamp and skip all-ND H.10 dates.",
            "The CFTC feature source remains SAMPLE_ONLY / NOT_ACCEPTED; H.10 target-source work does not admit the related forecasting hypothesis.",
        ],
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
        monday_dates = list(iter_mondays(start_monday, end_monday))
        if len(monday_dates) > MAX_WEEKS:
            raise ValueError(f"weekly archive request exceeds safety bound of {MAX_WEEKS}")
        result["expected_week_count"] = len(monday_dates)

        feed_status, feed_raw, feed_final = fetcher(ANNOUNCEMENTS_URL)
        if feed_status != 200:
            raise RuntimeError(f"official H.10 announcements feed HTTP {feed_status}")
        entries = parse_announcement_entries(feed_raw)
        notices = classify_h10_notices(entries)
        scope_start = start_monday
        scope_end = end_monday + timedelta(days=7)
        for notice in notices:
            correction_day = date.fromisoformat(notice["correction_date"])
            notice["in_archive_scope"] = scope_start <= correction_day <= scope_end
        in_scope_notices = [notice for notice in notices if notice["in_archive_scope"]]
        result["correction_notices"] = notices
        result["announcements_feed"] = {
            "url": ANNOUNCEMENTS_URL,
            "final_url": feed_final,
            "sha256": hashlib.sha256(feed_raw).hexdigest(),
            "parsed_entry_count": len(entries),
            "h10_correction_or_delay_notice_count": len(notices),
        }

        weekly_pages = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(fetch_week, monday, fetcher): monday for monday in monday_dates}
            for future in as_completed(futures):
                weekly_pages.append(future.result())
        weekly_pages.sort(key=lambda item: item["scheduled_monday"])
        missing = [item["scheduled_monday"] for item in weekly_pages if item["release_date"] is None]
        result["missing_week_mondays"] = missing
        found = [item for item in weekly_pages if item["release_date"] is not None]
        announced_or_known_correction_dates = {
            notice["correction_date"]
            for notice in in_scope_notices
            if notice["scope"] != "PUBLISHING_DELAY"
        } | {
            candidate for candidate in SPECIAL_CORRECTION_CANDIDATES
            if scope_start <= date.fromisoformat(candidate) <= scope_end
        }
        unclassified_off_schedule_pages = [
            {
                "scheduled_monday": item["scheduled_monday"],
                **attempt,
            }
            for item in weekly_pages
            for attempt in item["attempts"]
            if attempt.get("reason") == "REPORTING_WEEK_MISMATCH"
            and attempt["date"] not in announced_or_known_correction_dates
        ]
        result["unclassified_off_schedule_pages"] = unclassified_off_schedule_pages
        result["found_week_count"] = len(found)

        weekly_release_dates = {item["release_date"] for item in found}
        for item in found:
            if item["shift_days"]:
                monday = date.fromisoformat(item["scheduled_monday"])
                delay_notice = any(
                    notice["scope"] == "PUBLISHING_DELAY"
                    and (
                        notice["announcement_date"] == item["scheduled_monday"]
                        or item["scheduled_monday"] in (notice["title"] + " " + notice["body"])
                    )
                    for notice in notices
                )
                item["shift_reason"] = (
                    "FEDERAL_HOLIDAY" if is_federal_holiday(monday)
                    else "ANNOUNCED_DELAY" if delay_notice
                    else "UNEXPLAINED_SHIFT"
                )
                result["shifted_release_weeks"].append({
                    "scheduled_monday": item["scheduled_monday"],
                    "actual_release_date": item["release_date"],
                    "shift_days": item["shift_days"],
                    "reason": item["shift_reason"],
                })

        correction_dates = sorted({
            notice["correction_date"]
            for notice in in_scope_notices
            if notice["target_panel_relevance"] in {
                "PRIMARY_PANEL_RELEVANT",
                "EXCLUDED_VEF_DIAGNOSTIC",
                "UNRESOLVED_PRIMARY_PANEL",
            }
        } | {
            candidate for candidate in SPECIAL_CORRECTION_CANDIDATES
            if scope_start <= date.fromisoformat(candidate) <= scope_end
        })
        special_pages = []
        for date_text in correction_dates:
            if date_text in weekly_release_dates:
                continue
            release_date = date.fromisoformat(date_text)
            status, raw, final_url, url = _fetch_with_bounded_retry(release_date, fetcher)
            if status == 404:
                special_pages.append({
                    "release_date": date_text,
                    "found": False,
                    "reason": "NO_SEPARATE_ARCHIVED_RELEASE_PAGE",
                    "url": url,
                })
                continue
            parsed = parse_h10_release(raw, date_text)
            special_pages.append({
                "release_date": date_text,
                "found": True,
                "url": url,
                "final_url": final_url,
                "last_update": parse_last_update(raw),
                "parsed": parsed,
                "is_weekly": False,
            })

        all_pages = found + [item for item in special_pages if item.get("found")]
        all_pages.sort(key=lambda item: (item["release_date"], 0 if item["is_weekly"] else 1))
        first_release = {}
        correction_rows = []
        overlaps = []
        for page in all_pages:
            parsed = page["parsed"]
            for observation_date in parsed["reporting_dates"]:
                values = _values_for_date(parsed, observation_date)
                if observation_date not in first_release:
                    first_release[observation_date] = {
                        "release_date": page["release_date"],
                        "values": values,
                        "page_sha256": parsed["page_sha256"],
                    }
                    continue
                prior = first_release[observation_date]
                common_codes = sorted(set(prior["values"]) & set(values))
                changed = [
                    code for code in common_codes
                    if not _same_value(prior["values"][code], values[code])
                ]
                overlaps.append({
                    "observation_date": observation_date,
                    "first_release_date": prior["release_date"],
                    "later_release_date": page["release_date"],
                    "changed_currency_count": len(changed),
                    "changed_currency_codes": changed,
                    "first_release_page_sha256": prior["page_sha256"],
                    "later_page_sha256": parsed["page_sha256"],
                    "later_page_is_weekly": page["is_weekly"],
                })
                for code in changed:
                    correction_rows.append({
                        "observation_date": observation_date,
                        "currency_code": code,
                        "first_release_date": prior["release_date"],
                        "correction_release_date": page["release_date"],
                        "first_release_value": prior["values"][code],
                        "corrected_value": values[code],
                        "first_release_page_sha256": prior["page_sha256"],
                        "correction_page_sha256": parsed["page_sha256"],
                    })
        result["overlap_events"] = overlaps

        weekly_metadata = [_page_metadata(page) for page in found]
        special_metadata = []
        for page in special_pages:
            if page.get("found"):
                special_metadata.append(_page_metadata(page))
            else:
                special_metadata.append({k: v for k, v in page.items() if k != "parsed"})
        result["weekly_pages"] = weekly_metadata
        result["special_correction_pages"] = special_metadata

        code_sets = [
            set(page["parsed"]["eligible_currency_codes"])
            for page in found
        ]
        common_codes = sorted(set.intersection(*code_sets)) if code_sets else []
        result["common_eligible_currency_codes"] = common_codes
        unknown_rows = sorted({
            country
            for page in all_pages
            for country in page["parsed"]["unknown_country_rows"]
        })

        all_observation_dates = sorted(first_release)
        if not all_observation_dates:
            raise RuntimeError("no H.10 observation dates were reconstructed")
        expected_weekdays = list(_weekday_range(
            date.fromisoformat(all_observation_dates[0]),
            date.fromisoformat(all_observation_dates[-1]),
        ))
        missing_observation_dates = sorted(set(expected_weekdays) - set(all_observation_dates))
        daily_rows = []
        all_nd_dates = []
        below_minimum_dates = []
        for observation_date in all_observation_dates:
            values = first_release[observation_date]["values"]
            available = sum(values.get(code) is not None for code in common_codes)
            daily_rows.append({
                "observation_date": observation_date,
                "available_common_eligible_currencies": available,
                "common_eligible_currency_count": len(common_codes),
                "all_nd": available == 0,
                "first_release_date": first_release[observation_date]["release_date"],
            })
            if available == 0:
                all_nd_dates.append(observation_date)
            elif available < PRIMARY_MIN_CURRENCIES:
                below_minimum_dates.append({
                    "observation_date": observation_date,
                    "available": available,
                })

        last_update_after_release = [
            page["release_date"]
            for page in weekly_metadata
            if page["last_update_after_release"]
        ]
        unexplained_all_nd_dates = [
            observation_date for observation_date in all_nd_dates
            if not is_federal_holiday(date.fromisoformat(observation_date))
        ]
        unresolved_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "UNRESOLVED_PRIMARY_PANEL"
        ]
        relevant_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "PRIMARY_PANEL_RELEVANT"
        ]
        preserved_primary_corrections = []
        for notice in relevant_notices:
            date_text = notice["correction_date"]
            matching_pages = [
                page for page in all_pages
                if page["release_date"] == date_text
            ]
            if not matching_pages:
                continue
            overlap_dates = set(matching_pages[0]["parsed"]["reporting_dates"])
            related = [item for item in overlaps if item["observation_date"] in overlap_dates]
            if related:
                preserved_primary_corrections.append({
                    "notice_date": notice["announcement_date"],
                    "correction_date": date_text,
                    "overlap_count": len(related),
                    "changed_value_count": sum(item["changed_currency_count"] for item in related),
                })

        weekly_overlap_events = [
            item for item in overlaps if item["later_page_is_weekly"]
        ]
        result["weekly_overlap_events"] = weekly_overlap_events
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
        unexplained_shifts = [
            item for item in result["shifted_release_weeks"]
            if item["reason"] == "UNEXPLAINED_SHIFT"
        ]
        unresolved_last_updates = [
            item for item in weekly_metadata
            if not item["last_update"] or (item["last_update_after_release"]
            and not any(
                notice["scope"] in {"DOLLAR_INDEX_ONLY", "VEF_ONLY", "DDP_ONLY"}
                and notice["correction_date"] == item["last_update"]
                for notice in in_scope_notices
            ))
        ]

        panel_hash, panel_bytes = _write_panel(Path(panel_output), first_release, common_codes)
        corrections_hash, corrections_bytes = _write_corrections(Path(corrections_output), correction_rows)
        result["panel_artifact"] = {
            "path": str(panel_output),
            "sha256": panel_hash,
            "bytes": panel_bytes,
            "rows": len(all_observation_dates) * len(common_codes),
            "observation_dates": len(all_observation_dates),
            "currency_codes": common_codes,
        }
        result["corrections_artifact"] = {
            "path": str(corrections_output),
            "sha256": corrections_hash,
            "bytes": corrections_bytes,
            "changed_value_rows": len(correction_rows),
        }
        result["daily_coverage"] = {
            "observation_date_start": all_observation_dates[0],
            "observation_date_end": all_observation_dates[-1],
            "expected_weekday_count": len(expected_weekdays),
            "observed_date_count": len(all_observation_dates),
            "missing_weekday_dates": missing_observation_dates,
            "all_currency_nd_dates": all_nd_dates,
            "all_currency_nd_dates_not_federal_holidays": unexplained_all_nd_dates,
            "dates_below_18_available_eligible_currencies": below_minimum_dates,
            "daily_rows": daily_rows,
        }
        result["first_vintage_integrity"] = (
            "UNRESOLVED"
            if unresolved_notices or unresolved_last_updates or unexplained_overlaps
            else "PRESERVED_WITH_SEPARATE_CORRECTION_PAGES"
        )
        result["correction_reconciliation"] = {
            "h10_correction_or_delay_notice_count": len(notices),
            "in_archive_scope_notice_count": len(in_scope_notices),
            "primary_panel_relevant_notice_count": len(relevant_notices),
            "unresolved_primary_panel_notice_count": len(unresolved_notices),
            "preserved_primary_corrections": preserved_primary_corrections,
            "unexplained_changed_overlaps": unexplained_overlaps,
            "pages_with_last_update_after_release": last_update_after_release,
            "pages_missing_last_update": [item["release_date"] for item in weekly_metadata if not item["last_update"]],
            "unresolved_first_vintage_pages": [item["release_date"] for item in unresolved_last_updates],
            "unclassified_vef_diagnostic_overlaps": unclassified_vef_diagnostic_overlaps,
            "excluded_vef_notice_count": sum(n["scope"] == "VEF_ONLY" for n in in_scope_notices),
            "excluded_index_notice_count": sum(n["scope"] == "DOLLAR_INDEX_ONLY" for n in in_scope_notices),
            "ddp_only_notice_count": sum(n["scope"] == "DDP_ONLY" for n in in_scope_notices),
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
            "all_expected_weekly_release_pages_found": len(found) == len(monday_dates) and not missing,
            "weekly_release_dates_unique": len({item["release_date"] for item in found}) == len(found),
            "weekly_release_pages_do_not_overlap": not weekly_overlap_events,
            "no_unclassified_off_schedule_pages": not unclassified_off_schedule_pages,
            "all_shifted_releases_explained": not unexplained_shifts,
            "weekday_observation_coverage_complete": not missing_observation_dates,
            "at_least_18_common_eligible_currencies": len(common_codes) >= PRIMARY_MIN_CURRENCIES,
            "no_unmapped_country_rows": not unknown_rows,
            "all_nonholiday_days_have_at_least_18_eligible_rates": not below_minimum_dates,
            "all_currency_nd_dates_explained_as_federal_holidays": not unexplained_all_nd_dates,
            "all_primary_corrections_preserved": not relevant_notices or len(preserved_primary_corrections) == len(relevant_notices),
            "no_unresolved_primary_correction_scope": not unresolved_notices,
            "no_unexplained_page_overlaps": not unexplained_overlaps,
            "first_vintage_pages_not_modified_after_release": not unresolved_last_updates,
        }
        accepted = all(result["acceptance_checks"].values())
        result["source_acceptance"] = "ACCEPTED_FOR_TARGET_CONSTRUCTION" if accepted else "NOT_ACCEPTED"
        result["source_evidence_tier"] = "VERIFIED" if accepted else "PROVISIONAL"
        result["archive_reconstruction_status"] = "COMPLETED"
        result["unknown_country_rows"] = unknown_rows
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["source_acceptance"] = "NOT_ACCEPTED"
        result["source_evidence_tier"] = "UNKNOWN"
        result["archive_reconstruction_status"] = "ERROR"
        result["errors"].append(f"{type(exc).__name__}: {exc}")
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
        "expected_week_count": result["expected_week_count"],
        "found_week_count": result["found_week_count"],
        "missing_week_count": len(result["missing_week_mondays"]),
        "observation_dates": result.get("daily_coverage", {}).get("observed_date_count"),
        "common_currency_count": len(result.get("common_eligible_currency_codes", [])),
        "correction_notice_count": len(result.get("correction_notices", [])),
        "first_vintage_integrity": result["first_vintage_integrity"],
        "errors": result["errors"],
    }, sort_keys=True))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
