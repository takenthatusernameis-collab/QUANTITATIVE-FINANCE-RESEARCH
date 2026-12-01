#!/usr/bin/env python3
"""Bounded, metadata-only feasibility screen for EIA weekly gas storage and NYMEX futures prices."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import xlrd
except ImportError:  # Installed by the task-specific source-preflight workflow.
    xlrd = None

SOURCE_SCREEN_ID = "QFR-SOURCE-EIA-WNGSR-REGIONAL-STORAGE-2026-12-01"
USER_AGENT = "QFR-public-research/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
URLS = {
    "current_release_csv": "https://ir.eia.gov/ngs/wngsr.csv",
    "history_xls": "https://ir.eia.gov/ngs/ngshistory.xls",
    "revision_history_xls": "https://ir.eia.gov/ngs/revisions.xls",
    "sampling_variability_xls": "https://ir.eia.gov/ngs/cvhistory.xls",
    "schedule_html": "https://ir.eia.gov/ngs/schedule.html",
    "revision_policy_html": "https://ir.eia.gov/ngs/revisions.html",
    "methodology_html": "https://ir.eia.gov/ngs/methodology.html",
    "sample_reselection_2024_html": "https://ir.eia.gov/ngs/samplechanges2024.html",
    "spot_prices_html": "https://www.eia.gov/dnav/ng/hist/rngwhhdD.htm",
    "spot_series_html": "https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm",
    "futures_definitions_html": "https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp",
    "region_transition_2015_html": "https://ir.eia.gov/ngs/faqregions.html",
    "sample_reselection_2018_html": "https://ir.eia.gov/ngs/samplechanges2018.html",
    "futures_contract_1_html": "https://www.eia.gov/dnav/ng/hist/rngc1d.htm",
    "futures_contract_2_html": "https://www.eia.gov/dnav/ng/hist/rngc2d.htm",
    "futures_contract_3_html": "https://www.eia.gov/dnav/ng/hist/rngc3d.htm",
}
MAX_BYTES = 30_000_000
TIMEOUT_SECONDS = 35
DATE_FORMATS = (
    "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y", "%d-%b-%y",
    "%b %d, %Y", "%B %d, %Y", "%Y-%m-%d %H:%M:%S",
)
MONTHS = {name.lower(): number for number, name in enumerate(
    ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
) if name}
REGIONAL_FEATURE_FIELDS = ("east", "midwest", "mountain", "pacific", "south_central")
FUTURES_CONSTANT_MATURITY_DAYS = 45
FUTURES_HISTORY_LAST_DATE = "2024-04-05"
FIRST_REGULAR_FIVE_REGION_WEEK_ENDING = "2015-11-13"
SPECIAL_EIA_CLOSURES = {date(2018, 12, 5)}


def fetch_bytes(url: str, *, max_bytes: int = MAX_BYTES):
    request = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,text/csv,application/vnd.ms-excel,*/*",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise RuntimeError(f"response exceeds {max_bytes} byte limit: {url}")
                headers = {str(k).lower(): str(v) for k, v in response.headers.items()}
                return int(response.status), body, response.geturl(), headers
        except HTTPError as exc:
            body = exc.read(max_bytes + 1)[:max_bytes]
            if exc.code >= 500 and attempt < 2:
                time.sleep(attempt + 1)
                continue
            return int(exc.code), body, exc.geturl(), {str(k).lower(): str(v) for k, v in exc.headers.items()}
        except URLError as exc:
            if attempt < 2:
                time.sleep(attempt + 1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def parse_date_text(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", value.strip())
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class TableRowParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
            self._cell = None


def parse_wngsr_csv(raw: bytes):
    text = raw.decode("utf-8-sig", errors="strict")
    match = re.search(
        r"Released:\s*(.+?)\s+for the Week Ending\s+([^\"\r\n]+)",
        text, re.IGNORECASE,
    )
    if not match:
        raise ValueError("current WNGSR CSV does not expose a parseable release timestamp and week-ending date")
    release_text = re.sub(r"\s*\(eastern time\)\s*$", "", match.group(1).strip(), flags=re.IGNORECASE)
    release_text = release_text.replace("a.m.", "AM").replace("p.m.", "PM").replace("A.M.", "AM").replace("P.M.", "PM")
    release_dt = None
    for fmt in ("%B %d, %Y at %I:%M %p", "%b %d, %Y at %I:%M %p"):
        try:
            release_dt = datetime.strptime(release_text, fmt)
            break
        except ValueError:
            pass
    if release_dt is None:
        raise ValueError(f"unrecognized WNGSR release timestamp: {release_text!r}")
    week_end = parse_date_text(match.group(2).strip())
    if not week_end:
        raise ValueError(f"unrecognized WNGSR week-ending date: {match.group(2)!r}")
    rows = list(csv.reader(io.StringIO(text)))
    known_regions = {"east", "midwest", "mountain", "pacific", "south central", "salt", "nonsalt", "total"}
    regions = []
    for row in rows:
        if row and row[0].strip().lower() in known_regions:
            regions.append(row[0].strip())
    return {
        "release_timestamp_local": release_dt.isoformat(timespec="minutes"),
        "release_timezone": "America/New_York",
        "week_ending": week_end,
        "region_rows": regions,
        "region_row_count": len(regions),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def parse_daily_price_html(raw: bytes, *, label: str, min_observations: int = 100):
    html = raw.decode("utf-8", errors="replace")
    parser = TableRowParser()
    parser.feed(html)
    pattern = re.compile(r"^(\d{4})\s+([A-Za-z]{3})-\s*(\d{1,2})\s+to\s+[A-Za-z]{3}-\s*(\d{1,2})$")
    observations = []
    for row in parser.rows:
        if len(row) < 6:
            continue
        row_label = row[0].replace("\xa0", " ").strip()
        match = pattern.match(row_label)
        if not match:
            continue
        year, month_name, first_day, last_day = match.groups()
        month = MONTHS.get(month_name.lower())
        if month is None:
            continue
        start = date(int(year), month, int(first_day))
        end = start + timedelta(days=4)
        if end.day != int(last_day):
            end_month = start.month + 1 if start.month < 12 else 1
            end_year = start.year if start.month < 12 else start.year + 1
            end = date(end_year, end_month, int(last_day))
        for offset, raw_value in enumerate(row[1:6]):
            value_text = raw_value.replace(",", "").strip()
            if not value_text or value_text in {"-", "--", "NA", "W"}:
                continue
            try:
                value = float(value_text)
            except ValueError as exc:
                raise ValueError(f"unparseable {label} value {value_text!r} on {start + timedelta(days=offset)}") from exc
            day = start + timedelta(days=offset)
            if day <= end:
                if value <= 0 or not math.isfinite(value):
                    raise ValueError(f"invalid {label} value on {day}")
                observations.append({"date": day.isoformat(), "value": value})
    observations.sort(key=lambda item: item["date"])
    dates = [item["date"] for item in observations]
    if len(dates) != len(set(dates)):
        raise ValueError(f"{label} page contains duplicate daily observations")
    if len(observations) < min_observations:
        raise ValueError(f"{label} parser found too few observations: {len(observations)}")
    return {
        "observation_count": len(observations),
        "first_date": dates[0],
        "last_date": dates[-1],
        "duplicate_dates": 0,
        "nonpositive_values": 0,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "observations": observations,
    }


def parse_spot_prices_html(raw: bytes, *, min_observations: int = 100):
    parsed = parse_daily_price_html(raw, label="Henry Hub spot price", min_observations=min_observations)
    parsed.pop("observations")
    parsed["target_source_note"] = (
        "EIA daily Henry Hub spot series; retained as a reference only, not the forecasting target."
    )
    return parsed


def _first_day_of_month_after(day: date, months_after: int):
    month_index = day.year * 12 + day.month - 1 + months_after
    year, month_zero = divmod(month_index, 12)
    return date(year, month_zero + 1, 1)


def _easter_sunday(year):
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _nymex_holidays_for_calendar_year(year):
    holidays = set()
    new_year = date(year, 1, 1)
    if new_year.weekday() == 5:
        holidays.add(new_year - timedelta(days=1))
    elif new_year.weekday() == 6:
        holidays.add(new_year + timedelta(days=1))
    else:
        holidays.add(new_year)

    fixed = [
        date(year, 7, 4),
        date(year, 12, 25),
    ]
    if year >= 2022:
        fixed.append(date(year, 6, 19))
    holidays.update(_observed_fixed_holiday(day) for day in fixed)
    holidays.update({
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _easter_sunday(year) - timedelta(days=2),
        _last_weekday(year, 5, 0),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 11, 3, 4),
    })
    return holidays


def nymex_settlement_holidays(year):
    candidates = set()
    for calendar_year in (year - 1, year, year + 1):
        candidates.update(_nymex_holidays_for_calendar_year(calendar_year))
    return {day for day in candidates if day.year == year}


def _add_nymex_business_days(day, offset):
    if offset == 0:
        return day
    step = 1 if offset > 0 else -1
    remaining = abs(offset)
    cursor = day
    while remaining:
        cursor += timedelta(days=step)
        holidays = nymex_settlement_holidays(cursor.year)
        if cursor.weekday() < 5 and cursor not in holidays:
            remaining -= 1
    return cursor


def _contract1_delivery_month(trade_date):
    for months_after in range(1, 7):
        delivery_month = _first_day_of_month_after(trade_date, months_after)
        last_trade_day = _add_nymex_business_days(delivery_month, -3)
        if trade_date <= last_trade_day:
            return delivery_month
    raise ValueError(f"unable to identify NYMEX Contract 1 delivery month on {trade_date}")


def build_constant_maturity_series(contract_observations, target_days=FUTURES_CONSTANT_MATURITY_DAYS):
    if target_days <= 0:
        raise ValueError("constant-maturity target must be positive")
    maps = {}
    for contract in (1, 2, 3):
        observations = contract_observations.get(contract)
        if not observations:
            raise ValueError(f"missing NYMEX contract {contract} observations")
        mapping = {}
        for item in observations:
            day = item["date"]
            if day in mapping:
                raise ValueError(f"duplicate NYMEX contract {contract} date {day}")
            value = float(item["value"])
            if value <= 0 or not math.isfinite(value):
                raise ValueError(f"invalid NYMEX contract {contract} value on {day}")
            mapping[day] = value
        maps[contract] = mapping

    all_dates = sorted(set().union(*(set(mapping) for mapping in maps.values())))
    result = []
    pair_counts = Counter()
    missing_pair_dates = []
    for day_text in all_dates:
        day = date.fromisoformat(day_text)
        first_delivery_month = _contract1_delivery_month(day)
        delivery_months = {
            contract: _first_day_of_month_after(first_delivery_month, contract - 1)
            for contract in (1, 2, 3)
        }
        delivery_days = {
            contract: (delivery_months[contract] - day).days
            for contract in (1, 2, 3)
        }
        if delivery_days[1] <= target_days <= delivery_days[2]:
            left, right = 1, 2
        elif delivery_days[2] <= target_days <= delivery_days[3]:
            left, right = 2, 3
        else:
            raise ValueError(f"45-day-to-delivery maturity is not bracketed by adjacent contracts on {day_text}")
        if day_text not in maps[left] or day_text not in maps[right]:
            missing_pair_dates.append(day_text)
            continue
        left_days, right_days = delivery_days[left], delivery_days[right]
        fraction = (target_days - left_days) / (right_days - left_days)
        value = maps[left][day_text] + fraction * (maps[right][day_text] - maps[left][day_text])
        if value <= 0 or not math.isfinite(value):
            raise ValueError(f"invalid constant-maturity price on {day_text}")
        result.append({"date": day_text, "value": value})
        pair_counts[f"{left}-{right}"] += 1

    if not result:
        raise ValueError("no valid 45-day-to-delivery observations were constructed")
    canonical = "".join(f'{item["date"]},{item["value"]:.12f}\n' for item in result).encode()
    return {
        "target_maturity_days_to_delivery_start": target_days,
        "observation_count": len(result),
        "first_date": result[0]["date"],
        "last_date": result[-1]["date"],
        "interpolation_pair_counts": dict(sorted(pair_counts.items())),
        "missing_pair_date_count": len(missing_pair_dates),
        "missing_pair_date_examples": missing_pair_dates[:20],
        "sha256": hashlib.sha256(canonical).hexdigest(),
        "synthetic_not_executable": True,
        "construction": (
            "Linear calendar-day interpolation to 45 days before delivery-month start. Contract 1 "
            "is selected using the NYMEX third-business-day-prior last-trading-day rule and the "
            "NYMEX settlement holiday calendar; Contract 2 and 3 are successive delivery months."
        ),
        "observations": result,
    }

def _nth_weekday(year, month, weekday, occurrence):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (occurrence - 1))


def _last_weekday(year, month, weekday):
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed_fixed_holiday(day):
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


def _federal_holidays_for_calendar_year(year):
    fixed = [
        date(year, 1, 1),
        date(year, 7, 4),
        date(year, 11, 11),
        date(year, 12, 25),
    ]
    if year >= 2021:
        fixed.append(date(year, 6, 19))
    holidays = {_observed_fixed_holiday(day) for day in fixed}
    holidays.update({
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _last_weekday(year, 5, 0),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 10, 0, 2),
        _nth_weekday(year, 11, 3, 4),
    })
    return holidays


def us_federal_holidays(year):
    candidates = set()
    for calendar_year in (year - 1, year, year + 1):
        candidates.update(_federal_holidays_for_calendar_year(calendar_year))
    return {day for day in candidates if day.year == year}


def _monday_friday_window(day):
    monday = day - timedelta(days=day.weekday())
    return [monday + timedelta(days=offset) for offset in range(5)]


def build_forecast_window_audit(revision_records, futures_observations):
    price_map = {item["date"]: float(item["value"]) for item in futures_observations}
    if len(price_map) != len(futures_observations):
        raise ValueError("constant-maturity futures target contains duplicate dates")
    if not price_map:
        raise ValueError("constant-maturity futures target is empty")
    first_price_date = min(price_map)
    last_price_date = max(price_map)
    records_by_date = defaultdict(list)
    for record in revision_records:
        records_by_date[record["date"]].append(record)

    pre_cutoff = 0
    duplicate_weeks = 0
    missing_region_rows = 0
    holiday_exclusions = 0
    missing_target_windows = 0
    outside_target_history = 0
    eligible = []
    sample_regime_counts = Counter()
    candidate_rows = 0
    start = date.fromisoformat(FIRST_REGULAR_FIVE_REGION_WEEK_ENDING)
    special_dates = set(SPECIAL_EIA_CLOSURES)

    for day_text in sorted(records_by_date):
        week_ending = date.fromisoformat(day_text)
        if week_ending < start:
            pre_cutoff += 1
            continue
        rows = records_by_date[day_text]
        if len(rows) != 1:
            duplicate_weeks += 1
            continue
        record = rows[0]
        if any(record.get("values", {}).get(field) is None for field in REGIONAL_FEATURE_FIELDS):
            missing_region_rows += 1
            continue
        candidate_rows += 1
        if week_ending.weekday() != 4:
            missing_target_windows += 1
            continue

        release_date = week_ending + timedelta(days=6)
        if release_date + timedelta(days=6) > date.fromisoformat(last_price_date):
            outside_target_history += 1
            continue
        if release_date.weekday() != 3:
            missing_target_windows += 1
            continue
        current_release_week = _monday_friday_window(release_date)
        next_release_date = release_date + timedelta(days=7)
        next_release_week = _monday_friday_window(next_release_date)
        holiday_dates = set()
        for year in {release_date.year, next_release_date.year}:
            holiday_dates.update(us_federal_holidays(year))
        if any(day in holiday_dates or day in special_dates for day in current_release_week + next_release_week):
            holiday_exclusions += 1
            continue

        target_dates = []
        cursor = release_date
        while len(target_dates) < 5:
            if cursor.weekday() < 5:
                target_dates.append(cursor)
            cursor += timedelta(days=1)
        target_nymex_holidays = set()
        for year in {day.year for day in target_dates}:
            target_nymex_holidays.update(nymex_settlement_holidays(year))
        if any(day in target_nymex_holidays for day in target_dates):
            holiday_exclusions += 1
            continue
        price_dates = [release_date - timedelta(days=1)] + target_dates
        if any(day.isoformat() not in price_map for day in price_dates):
            missing_target_windows += 1
            continue

        prices = [price_map[day.isoformat()] for day in price_dates]
        returns = [math.log(prices[index + 1] / prices[index]) for index in range(5)]
        realized_variance = sum(value * value for value in returns)
        sample_regime = "2015_sample_first_release" if week_ending < date(2018, 9, 7) else "2018_sample_first_release"
        sample_regime_counts[sample_regime] += 1
        eligible.append({
            "week_ending": day_text,
            "release_date": release_date.isoformat(),
            "sample_regime": sample_regime,
            "target_first_session": target_dates[0].isoformat(),
            "target_last_session": target_dates[-1].isoformat(),
            "realized_variance": realized_variance,
        })

    if not eligible:
        raise ValueError("no complete five-session WNGSR-to-NYMEX target windows were found")
    canonical = "".join(
        f'{row["week_ending"]},{row["release_date"]},{row["realized_variance"]:.16g}\n'
        for row in eligible
    ).encode()
    return {
        "first_regular_five_region_week_ending": FIRST_REGULAR_FIVE_REGION_WEEK_ENDING,
        "revision_rows_before_five_region_start_excluded": pre_cutoff,
        "candidate_complete_region_rows": candidate_rows,
        "duplicate_week_rows_excluded": duplicate_weeks,
        "missing_regional_value_rows_excluded": missing_region_rows,
        "holiday_or_special_schedule_weeks_excluded": holiday_exclusions,
        "missing_or_incomplete_futures_target_windows_excluded": missing_target_windows,
        "outside_target_history_rows_excluded": outside_target_history,
        "complete_forecast_window_count": len(eligible),
        "sample_regime_counts": dict(sorted(sample_regime_counts.items())),
        "first_week_ending": eligible[0]["week_ending"],
        "last_week_ending": eligible[-1]["week_ending"],
        "first_release_date": eligible[0]["release_date"],
        "last_release_date": eligible[-1]["release_date"],
        "target_first_session": eligible[0]["target_first_session"],
        "target_last_session": eligible[-1]["target_last_session"],
        "target_horizon_trading_sessions": 5,
        "target_definition": (
            "Sum of five squared daily log returns in the 45-calendar-day-to-delivery-start NYMEX series, "
            "from the prior Wednesday 2:30 p.m. close through the next Wednesday 2:30 p.m. close. "
            "The Thursday 2:30 p.m. close is after the regular 10:30 a.m. WNGSR release; the target "
            "ends before the next standard Thursday release."
        ),
        "target_price_first_date": first_price_date,
        "target_price_last_date": last_price_date,
        "forecast_window_sha256": hashlib.sha256(canonical).hexdigest(),
        "holiday_policy": (
            "Conservatively exclude a forecast if a U.S. federal holiday or the known 2018-12-05 "
            "national day of mourning occurs in its release week or the following report-release week, "
            "or if any target session is a NYMEX settlement holiday. Require all five target sessions "
            "and the prior Wednesday close."
        ),
        "sample_rows": eligible[:3] + eligible[-3:] if len(eligible) > 6 else eligible,
    }

def summarize_xls(raw: bytes, label: str):
    if xlrd is None:
        raise RuntimeError("xlrd==2.0.2 is required for legacy XLS inspection")
    if not raw or raw[:8].startswith(b"<!DOCTYP") or raw[:8].startswith(b"<html"):
        raise ValueError(f"{label} download is not an XLS workbook")
    book = xlrd.open_workbook(file_contents=raw, on_demand=True)
    sheet_summaries = []
    all_dates = []
    keyword_counts = Counter()
    for sheet in book.sheets():
        headers = []
        rows_to_scan = min(sheet.nrows, 30000)
        columns_to_scan = min(sheet.ncols, 40)
        nonempty_rows = 0
        for row_index in range(rows_to_scan):
            values = []
            row_nonempty = False
            for col_index in range(columns_to_scan):
                value = sheet.cell_value(row_index, col_index)
                if value in ("", None):
                    values.append("")
                    continue
                row_nonempty = True
                text = str(value).strip()
                values.append(text[:120])
                if isinstance(value, str):
                    lower = value.lower()
                    for term in ("original estimate", "reclassification", "revision", "week ending", "working gas"):
                        if term in lower:
                            keyword_counts[term] += 1
                date_value = None
                if sheet.cell_type(row_index, col_index) == xlrd.XL_CELL_DATE:
                    try:
                        date_value = xlrd.xldate_as_datetime(value, book.datemode).date().isoformat()
                    except Exception:
                        date_value = None
                else:
                    date_value = parse_date_text(text)
                if date_value:
                    all_dates.append(date_value)
            if row_nonempty:
                nonempty_rows += 1
            if row_index < 8:
                headers.append(values)
        sheet_summaries.append({
            "name": sheet.name,
            "rows": sheet.nrows,
            "columns": sheet.ncols,
            "rows_scanned": rows_to_scan,
            "scan_truncated": sheet.nrows > rows_to_scan or sheet.ncols > columns_to_scan,
            "nonempty_rows_scanned": nonempty_rows,
            "top_rows": headers,
        })
    if hasattr(book, "release_resources"):
        book.release_resources()
    unique_dates = sorted(set(all_dates))
    return {
        "label": label,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sheet_count": len(sheet_summaries),
        "sheets": sheet_summaries,
        "date_cell_count": len(all_dates),
        "unique_date_count": len(unique_dates),
        "first_detected_date": unique_dates[0] if unique_dates else None,
        "last_detected_date": unique_dates[-1] if unique_dates else None,
        "keyword_counts": dict(sorted(keyword_counts.items())),
    }




REGION_FIELDS = ("east", "midwest", "mountain", "pacific", "south_central", "salt", "nonsalt", "total_lower48")


def normalize_header(value):
    clean = re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())
    if clean in {"weekending", "weekendingdate"}:
        return "date"
    if clean in {"east", "eastregion"}:
        return "east"
    if clean in {"midwest", "midwestregion"}:
        return "midwest"
    if clean in {"mountain", "mountainregion"}:
        return "mountain"
    if clean in {"pacific", "pacificregion"}:
        return "pacific"
    if clean in {"southcentral", "southcentralregion"}:
        return "south_central"
    if clean == "salt":
        return "salt"
    if clean in {"nonsalt", "nonsaltregion"}:
        return "nonsalt"
    if clean in {"totallower48", "lower48total"}:
        return "total_lower48"
    if clean == "source":
        return "source"
    if clean == "explanation":
        return "explanation"
    return clean


def _numeric_cell(value):
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, str):
        try:
            number = float(value.strip().replace(",", ""))
            return number if math.isfinite(number) else None
        except ValueError:
            return None
    return None


def extract_weekly_records(raw: bytes, label: str, sheet_index: int = 0):
    if xlrd is None:
        raise RuntimeError("xlrd==2.0.2 is required for weekly vintage extraction")
    book = xlrd.open_workbook(file_contents=raw, on_demand=True)
    sheets = book.sheets()
    if sheet_index >= len(sheets):
        raise ValueError(f"{label} is missing sheet index {sheet_index}")
    sheet = sheets[sheet_index]
    header_row = None
    headers = []
    normalized = []
    for row_index in range(min(sheet.nrows, 40)):
        candidate = [str(sheet.cell_value(row_index, col)).strip() for col in range(sheet.ncols)]
        lowered = [value.lower() for value in candidate]
        if candidate and "week ending" in lowered[0] and any("east" in value for value in lowered):
            header_row = row_index
            headers = candidate
            normalized = [normalize_header(value) for value in headers]
            break
    if header_row is None or "date" not in normalized:
        raise ValueError(f"{label} has no identifiable weekly date/region header")
    date_col = normalized.index("date")
    source_col = normalized.index("source") if "source" in normalized else None
    explanation_col = normalized.index("explanation") if "explanation" in normalized else None
    field_cols = {field: normalized.index(field) for field in REGION_FIELDS if field in normalized}
    records = []
    for row_index in range(header_row + 1, sheet.nrows):
        raw_date = sheet.cell_value(row_index, date_col)
        if raw_date in ("", None):
            continue
        if sheet.cell_type(row_index, date_col) == xlrd.XL_CELL_DATE:
            try:
                date_text = xlrd.xldate_as_datetime(raw_date, book.datemode).date().isoformat()
            except Exception:
                continue
        else:
            date_text = parse_date_text(str(raw_date))
        if not date_text:
            continue
        source = str(sheet.cell_value(row_index, source_col)).strip() if source_col is not None else ""
        explanation = str(sheet.cell_value(row_index, explanation_col)).strip() if explanation_col is not None else ""
        values = {
            field: _numeric_cell(sheet.cell_value(row_index, col))
            for field, col in field_cols.items()
        }
        records.append({
            "date": date_text,
            "row_index": row_index,
            "source": source,
            "explanation": explanation,
            "values": values,
        })
    if hasattr(book, "release_resources"):
        book.release_resources()
    if not records:
        raise ValueError(f"{label} weekly table contains no dated records")
    return records


def _weekly_record_summary(records):
    grouped = defaultdict(list)
    for record in records:
        grouped[record["date"]].append(record)
    dates = sorted(grouped)
    gaps = []
    missing_weeks = 0
    irregular_intervals = 0
    for previous, current in zip(dates, dates[1:]):
        delta = (date.fromisoformat(current) - date.fromisoformat(previous)).days
        if delta != 7:
            gaps.append({"previous": previous, "current": current, "days": delta})
            if delta > 7 and delta % 7 == 0:
                missing_weeks += delta // 7 - 1
            else:
                irregular_intervals += 1
    duplicate_dates = {
        day: [
            {
                "row_index": item["row_index"],
                "source": item["source"],
                "explanation": item["explanation"][:300],
                "values": item["values"],
            }
            for item in items
        ]
        for day, items in grouped.items() if len(items) > 1
    }
    source_counts = Counter(record["source"] for record in records if record["source"])
    return {
        "row_count": len(records),
        "unique_date_count": len(dates),
        "duplicate_date_count": len(duplicate_dates),
        "duplicate_dates": duplicate_dates,
        "first_date": dates[0],
        "last_date": dates[-1],
        "dates_contiguous_weekly": bool(dates) and not gaps,
        "missing_week_count_between_observed_dates": missing_weeks,
        "irregular_interval_count": irregular_intervals,
        "gap_samples": gaps[:20],
        "rows_with_explanation": sum(bool(record["explanation"]) for record in records),
        "explanation_examples": [
            {"date": record["date"], "text": record["explanation"][:500]}
            for record in records if record["explanation"]
        ][:12],
        "source_counts": dict(sorted(source_counts.items())),
        "records": records,
    }


def audit_weekly_vintages(history_records, revision_records):
    history = _weekly_record_summary(history_records)
    revision = _weekly_record_summary(revision_records)
    history_by_date = defaultdict(list)
    revision_by_date = defaultdict(list)
    for record in history_records:
        history_by_date[record["date"]].append(record)
    for record in revision_records:
        revision_by_date[record["date"]].append(record)
    history_dates = set(history_by_date)
    revision_dates = set(revision_by_date)
    overlap_dates = history_dates & revision_dates
    comparisons = 0
    equal_values = 0
    changed_values = 0
    field_counts = Counter()
    changed_examples = []
    ambiguous_history_dates = []
    for day in sorted(overlap_dates):
        current_rows = history_by_date[day]
        if len(current_rows) != 1:
            ambiguous_history_dates.append(day)
            continue
        current = current_rows[0]
        for original in revision_by_date[day]:
            for field in REGION_FIELDS:
                original_value = original["values"].get(field)
                current_value = current["values"].get(field)
                if original_value is None or current_value is None:
                    continue
                comparisons += 1
                field_counts[field] += 1
                if abs(original_value - current_value) <= 1e-9:
                    equal_values += 1
                else:
                    changed_values += 1
                    if len(changed_examples) < 20:
                        changed_examples.append({
                            "date": day,
                            "revision_row_index": original["row_index"],
                            "field": field,
                            "original_archive_value": original_value,
                            "current_history_value": current_value,
                            "explanation": original["explanation"][:300],
                        })
    revision_first = date.fromisoformat(revision["first_date"])
    revision_last = date.fromisoformat(revision["last_date"])
    history_within_revision_range = {
        day for day in history_dates
        if revision_first <= date.fromisoformat(day) <= revision_last
    }
    history_after_revision_last = sorted(
        day for day in history_dates if date.fromisoformat(day) > revision_last
    )
    history_before_revision_first = sorted(
        day for day in history_dates if date.fromisoformat(day) < revision_first
    )
    official_five_region_cutoff = "2015-11-06"
    return {
        "history": {key: value for key, value in history.items() if key != "records"},
        "revision_archive": {key: value for key, value in revision.items() if key != "records"},
        "revision_dates_missing_from_current_history": sorted(revision_dates - history_dates)[:50],
        "revision_dates_missing_from_current_history_count": len(revision_dates - history_dates),
        "revision_date_coverage_fraction_within_its_observed_range": (
            len(revision_dates & history_within_revision_range) / len(history_within_revision_range)
            if history_within_revision_range else None
        ),
        "revision_dates_before_official_five_region_cutoff": sum(day < official_five_region_cutoff for day in revision_dates),
        "revision_dates_on_or_after_official_five_region_cutoff": sum(day >= official_five_region_cutoff for day in revision_dates),
        "history_dates_before_revision_archive_start_count": len(history_before_revision_first),
        "history_dates_after_revision_archive_tail_count": len(history_after_revision_last),
        "history_dates_after_revision_archive_tail_first": history_after_revision_last[0] if history_after_revision_last else None,
        "history_dates_after_revision_archive_tail_last": history_after_revision_last[-1] if history_after_revision_last else None,
        "overlap_unique_date_count": len(overlap_dates),
        "ambiguous_current_history_dates": ambiguous_history_dates[:20],
        "value_comparison": {
            "numeric_comparisons": comparisons,
            "equal_values": equal_values,
            "changed_values": changed_values,
            "changed_fraction": changed_values / comparisons if comparisons else None,
            "compared_by_field": dict(sorted(field_counts.items())),
            "changed_examples": changed_examples,
        },
        "interpretation": (
            "The revision workbook has a continuous weekly date panel over its observed range; "
            "this is consistent with, but does not prove, an original-estimate archive. "
            "Duplicate dates, explanation rows and original-versus-current value differences "
            "must be interpreted against EIA's revision policy before any first-release reconstruction."
            if revision["dates_contiguous_weekly"] else
            "The revision workbook is not a continuous weekly panel; gaps and duplicate dates require a sparse-revision interpretation."
        ),
    }


def html_text(raw: bytes):
    text = raw.decode("utf-8", errors="replace")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def run_preflight(fetcher=fetch_bytes, retrieved_at=None, provenance=None):
    now = retrieved_at or datetime.now(timezone.utc)
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": now.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "provenance": provenance or {},
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "urls": URLS,
        "http": {},
        "workbooks": {},
        "current_release": {},
        "spot_price_reference": {},
        "documentation_checks": {},
        "acceptance_checks": {},
        "limitations": [
            "The weekly history file is a current archive snapshot and may contain revisions to prior observations.",
            "EIA says the separate revisions/reclassifications file preserves the original estimate and accompanying note from November 2015 onward; its actual schema, completeness and reconstruction order still require independent validation.",
            "The public revision policy does not expose every sub-threshold respondent resubmission as a published revision; the published first-release series must not be confused with EIA's internal analytical database.",
            "Twenty pre-cutoff rows are historical five-region backfill, and the week ending 2015-11-06 was a special replacement release rather than a normal weekly five-region release; the point-in-time panel starts with the first regular five-region report for week ending 2015-11-13.",
            "The 2018 sample transition creates a regime break; the 2024 sample transition is outside the futures-target period ending 2024-04-05.",
            "The daily Henry Hub spot series is retained only as context because its exact daily assessment timestamp was not established; it is not the forecasting target.",
            "The target is a 45-calendar-day-to-delivery-start synthetic series interpolated from official NYMEX Contract 1/2/3 daily closes. Contract rolls use the third-business-day-prior rule and a NYMEX settlement calendar; historical holiday-calendar changes still require audit. It is not a directly executable contract and EIA futures history ends after 2024-04-05.",
            "Historical release exceptions are not fully reconstructed. The source screen conservatively excludes weeks with federal holidays or the known 2018-12-05 national day of mourning in the release week or following report week, and requires all five target sessions.",
            "Prior literature already studies aggregate storage levels, seasonal inventory deviations and storage-announcement volatility. Regional shock dispersion is a distinct candidate mechanism, not a proven novelty claim.",
            "This is a metadata/source-feasibility screen only. It does not admit a hypothesis, implement a model, inspect an empirical forecast result or establish a trading edge.",
        ],
    }
    bodies = {}
    for key, url in URLS.items():
        status, body, final_url, headers = fetcher(url)
        if status != 200:
            raise RuntimeError(f"{key} returned HTTP {status}: {final_url}")
        bodies[key] = body
        result["http"][key] = {
            "status": status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "final_url": final_url,
            "content_type": headers.get("content-type"),
            "last_modified": headers.get("last-modified"),
        }

    result["current_release"] = parse_wngsr_csv(bodies["current_release_csv"])
    for key in ("history_xls", "revision_history_xls", "sampling_variability_xls"):
        result["workbooks"][key] = summarize_xls(bodies[key], key)
    history_records = extract_weekly_records(bodies["history_xls"], "history_xls", sheet_index=0)
    revision_records = extract_weekly_records(bodies["revision_history_xls"], "revision_history_xls", sheet_index=0)
    result["vintage_reconstruction_audit"] = audit_weekly_vintages(history_records, revision_records)
    result["spot_price_reference"] = parse_spot_prices_html(bodies["spot_prices_html"])
    contract_pages = {}
    contract_observations = {}
    for contract in (1, 2, 3):
        key = f"futures_contract_{contract}_html"
        parsed = parse_daily_price_html(bodies[key], label=f"NYMEX Contract {contract}")
        contract_observations[contract] = [
            item for item in parsed["observations"]
            if "2015-11-18" <= item["date"] <= FUTURES_HISTORY_LAST_DATE
        ]
        contract_pages[str(contract)] = {field: value for field, value in parsed.items() if field != "observations"}
    constant_maturity = build_constant_maturity_series(contract_observations)
    window_audit = build_forecast_window_audit(revision_records, constant_maturity["observations"])
    result["futures_target"] = {
        "contract_pages": contract_pages,
        "constant_maturity": {field: value for field, value in constant_maturity.items() if field != "observations"},
        "forecast_window_audit": window_audit,
        "price_close_time": "2:30 p.m. Eastern (EIA-published NYMEX official daily close)",
        "contract_roll_rule": "Contract 1 last trades on the third NYMEX business day before delivery-month start; Contract 2/3 are successive delivery months.",
        "target_not_directly_executable": True,
        "sample_price_range": {"start": "2015-11-18", "end": FUTURES_HISTORY_LAST_DATE},
    }

    schedule = html_text(bodies["schedule_html"]).lower()
    revision = html_text(bodies["revision_policy_html"]).lower()
    methodology = html_text(bodies["methodology_html"]).lower()
    sample_change = html_text(bodies["sample_reselection_2024_html"]).lower()
    sample_change_2018 = html_text(bodies["sample_reselection_2018_html"]).lower()
    region_transition_2015 = html_text(bodies["region_transition_2015_html"]).lower()
    spot_series = html_text(bodies["spot_series_html"]).lower()
    futures_definitions = html_text(bodies["futures_definitions_html"]).lower()
    result["documentation_checks"] = {
        "schedule_mentions_thursday_1030_et": "10:30 a.m. eastern" in schedule and "thursdays" in schedule,
        "revision_file_original_estimate_note": "original estimate prior to the revision" in revision,
        "revision_file_begins_november_2015": "beginning in november 2015" in revision,
        "published_revision_threshold_4_bcf": "at least 4 billion cubic feet" in revision,
        "unscheduled_revision_threshold_10_bcf": "at least 10 bcf" in revision,
        "five_regions_and_2015_transition": "five regions" in methodology and "november 19, 2015" in methodology,
        "2018_sample_features": "2018 sample" in methodology and "salt and nonsalt" in methodology,
        "2024_sample_reselection_documented": "2024 sample" in sample_change and "unpublished revisions" in sample_change,
        "2015_first_regular_five_region_release_mapped": "november 19, 2015" in region_transition_2015 and "week ending november 13, 2015" in region_transition_2015 and "november 16, 2015" in region_transition_2015,
        "2018_sample_transition_documented": "september 13, 2018" in sample_change_2018 and "july 13, 2018" in sample_change_2018 and "august 31, 2018" in sample_change_2018,
        "spot_price_series_present": "henry hub" in spot_series and "spot price" in spot_series,
        "futures_close_time_documented": "2:30 p.m." in futures_definitions,
        "contract1_expiry_rule_documented": "contract 1" in futures_definitions and "three business days prior" in futures_definitions,
        "successive_contract_months_documented": "contract 2-4" in futures_definitions and "successive delivery months" in futures_definitions,
        "futures_history_end_date_disclosed": "after april 5, 2024" in spot_series,
        "three_daily_futures_contract_pages_parsed": len(contract_pages) == 3 and all(item["observation_count"] >= 100 for item in contract_pages.values()),
    }
    checks = {
        "all_http_requests_succeeded": len(result["http"]) == len(URLS),
        "current_release_timestamp_and_week_end_parsed": bool(result["current_release"].get("release_timestamp_local") and result["current_release"].get("week_ending")),
        "current_release_contains_regional_rows": result["current_release"].get("region_row_count", 0) >= 5,
        "history_workbook_parsed": result["workbooks"]["history_xls"].get("sheet_count", 0) > 0,
        "revision_workbook_parsed": result["workbooks"]["revision_history_xls"].get("sheet_count", 0) > 0,
        "sampling_variability_workbook_parsed": result["workbooks"]["sampling_variability_xls"].get("sheet_count", 0) > 0,
        "spot_price_reference_parsed": result["spot_price_reference"].get("observation_count", 0) >= 100,
        "daily_futures_target_constructed": result["futures_target"]["constant_maturity"].get("observation_count", 0) >= 100,
        "five_session_forecast_windows_available": result["futures_target"]["forecast_window_audit"].get("complete_forecast_window_count", 0) >= 200,
        "release_schedule_documented": result["documentation_checks"]["schedule_mentions_thursday_1030_et"],
        "original_revision_history_documented": result["documentation_checks"]["revision_file_original_estimate_note"] and result["documentation_checks"]["revision_file_begins_november_2015"],
        "structural_breaks_documented": result["documentation_checks"]["five_regions_and_2015_transition"] and result["documentation_checks"]["2018_sample_features"] and result["documentation_checks"]["2024_sample_reselection_documented"] and result["documentation_checks"]["2018_sample_transition_documented"],
        "five_region_first_regular_release_date_documented": result["documentation_checks"]["2015_first_regular_five_region_release_mapped"],
        "futures_target_timing_documented": result["documentation_checks"]["futures_close_time_documented"] and result["documentation_checks"]["futures_history_end_date_disclosed"] and result["documentation_checks"]["contract1_expiry_rule_documented"] and result["documentation_checks"]["successive_contract_months_documented"],
        "futures_target_cutoff_matches_documentation": result["futures_target"]["constant_maturity"].get("last_date") == FUTURES_HISTORY_LAST_DATE,
        "vintage_reconstruction_audit_completed": result["vintage_reconstruction_audit"]["revision_archive"]["row_count"] > 0 and result["vintage_reconstruction_audit"]["history"]["row_count"] > 0,
    }
    result["acceptance_checks"] = checks
    result["source_acceptance"] = "NOT_ACCEPTED"
    result["source_acceptance_reasons"] = [
        "The official revisions workbook provides original estimates prior to published revisions, but this preflight compares original and current values rather than reconstructing every intermediate historical vintage. The candidate must use the original-estimate panel and must not silently substitute current-history values.",
        "The point-in-time feature sample starts with the first regular five-region report for week ending 2015-11-13; 20 historical backfill rows plus the 2015-11-06 special-transition week are excluded. The 2018 sample regime starts with week ending 2018-09-07; the eight prior transition weeks retain first-release 2015-sample values and require a frozen regime/transition sensitivity.",
        "The 45-calendar-day-to-delivery-start NYMEX target is a synthetic interpolation, not a directly executable contract. Its history ends 2024-04-05, and the target sample must be truncated to complete five-session windows before that cutoff.",
        "The holiday filter is conservative but does not yet prove every historical WNGSR release timestamp; any additional weather or special-schedule exceptions must be reconciled before admission.",
        "The daily Henry Hub spot series is not used as target because its exact assessment timestamp was not established. The futures close is documented at 2:30 p.m., after the standard 10:30 a.m. Thursday WNGSR release.",
        "The economic novelty screen remains preliminary and must establish incremental information beyond national storage surprise, seasonality and recent futures volatility.",
    ]
    return result


def execution_exit_code(result):
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args(argv)
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    try:
        if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
            raise ValueError("source SHA must be a full lowercase 40-character commit")
        if not args.source_comment_id.isdigit() or args.source_control_pr != "15" or args.source_actor != "takenthatusernameis-collab":
            raise ValueError("dispatch provenance does not match the authorized control PR contract")
        result = run_preflight(provenance=provenance)
    except Exception as exc:
        result = {
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "provenance": provenance,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "current_release": result.get("current_release"),
        "spot_price_reference": result.get("spot_price_reference"),
        "futures_target": {key: value for key, value in result.get("futures_target", {}).items() if key != "contract_pages"},
        "acceptance_checks": result.get("acceptance_checks"),
        "error": result.get("error"),
    }, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
