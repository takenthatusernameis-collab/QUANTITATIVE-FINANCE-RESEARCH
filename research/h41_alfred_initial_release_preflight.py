from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal, InvalidOperation
import re
import zipfile
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit, parse_qsl
from urllib.request import HTTPCookieProcessor, Request, build_opener
from http.cookiejar import CookieJar

from research.h41_reserve_source_preflight import FetchResult, html_to_text, validate_provenance

CANDIDATE_ID = "QFR-2026-11-30-H41-RESERVE-SUPPLY-SOFR-TAIL-01"
SERIES_ID = "WRESBAL"
SERIES_PAGE = "https://alfred.stlouisfed.org/series?seid=WRESBAL"
DOWNLOAD_PAGE = "https://alfred.stlouisfed.org/series/downloaddata?seid=WRESBAL"
SOURCE_MANIFEST = Path("reports/generated/h41-reserve-source-preflight/46347784441/preflight.json")
START_DATE = "2018-01-03"
END_DATE = "2026-11-25"
USER_AGENT = "QFR-H41-ALFRED-initial-release-preflight/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
OPENER = build_opener(HTTPCookieProcessor(CookieJar()))


class FormParser(HTMLParser):
    """Parse download controls whether they are nested in or associated with a form."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.forms, self.form, self.select, self.option = [], None, None, None
        self.button = None
        self.page_controls = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            if self.form is not None:
                self.forms.append(self.form)
            self.form = {
                "id": a.get("id") or "",
                "name": a.get("name") or "",
                "action": a.get("action") or "",
                "method": (a.get("method") or "GET").upper(),
                "controls": [],
            }
        elif tag == "input":
            control = {
                "kind": "input", "name": a.get("name") or "", "value": a.get("value") or "",
                "type": (a.get("type") or "text").lower(), "checked": "checked" in a,
                "form_id": a.get("form") or "",
            }
            (self.form["controls"] if self.form is not None else self.page_controls).append(control)
        elif tag == "select":
            self.select = {"kind": "select", "name": a.get("name") or "", "form_id": a.get("form") or "", "options": []}
        elif tag == "button":
            self.button = {
                "kind": "input",
                "name": a.get("name") or "",
                "value": a.get("value") or "",
                "type": (a.get("type") or "submit").lower(),
                "checked": False,
                "form_id": a.get("form") or "",
                "text": "",
            }
        elif tag == "option" and self.select is not None:
            self.option = {"value": a.get("value"), "selected": "selected" in a, "text": ""}

    def handle_data(self, data):
        if self.option is not None:
            self.option["text"] += data
        elif self.button is not None:
            self.button["text"] += data

    def handle_endtag(self, tag):
        if tag == "option" and self.option is not None and self.select is not None:
            self.select["options"].append(self.option)
            self.option = None
        elif tag == "select" and self.select is not None:
            (self.form["controls"] if self.form is not None else self.page_controls).append(self.select)
            self.select = None
        elif tag == "button" and self.button is not None:
            (self.form["controls"] if self.form is not None else self.page_controls).append(self.button)
            self.button = None
        elif tag == "form" and self.form is not None:
            if self.select is not None:
                self.form["controls"].append(self.select)
                self.select = None
            self.forms.append(self.form)
            self.form = None


def _normalized_option_text(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _has_option(control: dict, phrase: str) -> bool:
    return control.get("kind") == "select" and any(
        _normalized_option_text(option.get("text", "")).find(_normalized_option_text(phrase)) >= 0
        for option in control.get("options", [])
    )


def _control_summary(control: dict) -> dict:
    if control.get("kind") == "input":
        summary = {"kind": "input", "name": control.get("name", ""), "type": control.get("type", ""), "form_id": control.get("form_id", "")}
        if control.get("type") == "submit":
            summary["label"] = str(control.get("value") or control.get("text") or "").strip()[:100]
        return summary
    labels = [str(option.get("text", "")).strip()[:100] for option in control.get("options", [])]
    return {
        "kind": "select",
        "name": control.get("name", ""),
        "form_id": control.get("form_id", ""),
        "option_count": len(labels),
        "option_labels": labels[:20],
        "option_labels_truncated": len(labels) > 20,
    }


def summarize_download_form(payload: bytes, page_url: str = DOWNLOAD_PAGE) -> dict:
    """Return non-sensitive form structure; never include hidden-input values or cookies."""
    parser = FormParser()
    parser.feed(payload.decode("utf-8", errors="replace"))
    forms = []
    for form in parser.forms:
        action = urljoin(page_url, form.get("action") or page_url)
        forms.append({
            "id": form.get("id", ""),
            "name": form.get("name", ""),
            "action_path": urlsplit(action).path,
            "method": form.get("method", ""),
            "controls": [_control_summary(control) for control in form.get("controls", [])],
        })
    body_lower = payload.decode("utf-8", errors="replace").lower()
    challenge_markers = [
        marker for marker in ("captcha", "cloudflare", "access denied", "enable javascript", "request blocked", "rate limit")
        if marker in body_lower
    ]
    return {
        "form_count": len(forms),
        "forms": forms,
        "page_controls": [_control_summary(control) for control in parser.page_controls],
        "challenge_markers": challenge_markers,
    }


def resolve_form_action(page_url: str, action: str) -> str:
    """Resolve a form action while preserving same-origin query context such as ALFRED's series ID."""
    resolved = urljoin(page_url, action or page_url)
    action_parts, page_parts = urlsplit(resolved), urlsplit(page_url)
    if action_parts.netloc.lower() == page_parts.netloc.lower():
        action_query = list(parse_qsl(action_parts.query, keep_blank_values=True))
        existing_names = {name for name, _ in action_query}
        action_query.extend(
            (name, value)
            for name, value in parse_qsl(page_parts.query, keep_blank_values=True)
            if name not in existing_names
        )
        resolved = urlunsplit((
            action_parts.scheme,
            action_parts.netloc,
            action_parts.path,
            urlencode(action_query),
            action_parts.fragment,
        ))
    return resolved


def parse_download_form(payload: bytes, page_url: str = DOWNLOAD_PAGE) -> dict:
    parser = FormParser()
    parser.feed(payload.decode("utf-8", errors="replace"))

    download_forms = []
    for candidate in parser.forms:
        action = urljoin(page_url, candidate.get("action") or page_url)
        action_path = urlsplit(action).path.lower()
        if "downloaddata" in action_path or "download" in candidate.get("id", "").lower() or "download" in candidate.get("name", "").lower():
            download_forms.append(candidate)

    with_initial = [candidate for candidate in download_forms if any(
        _has_option(control, "Observations, Initial Release Only") for control in candidate["controls"]
    )]
    if len(with_initial) == 1:
        form = with_initial[0]
    elif len(download_forms) == 1:
        form = download_forms[0]
    else:
        diagnostic = summarize_download_form(payload, page_url)
        raise ValueError("ALFRED download form could not be identified unambiguously; structure=" + json.dumps(diagnostic, sort_keys=True))

    controls = list(form["controls"])
    form_id = form.get("id", "")
    for control in parser.page_controls:
        associated = bool(form_id and control.get("form_id") == form_id)
        unbound_data_control = not control.get("form_id") and (
            _has_option(control, "Observations, Initial Release Only")
            or _has_option(control, "Zipped Tab Delimited Text")
            or _has_option(control, "Zipped Excel")
            or (control.get("kind") == "input" and control.get("name", "").lower() in {
                "seid", "observation_start", "observation_end", "observationstart", "observationend", "cosd", "coed"
            })
        )
        if associated or unbound_data_control:
            controls.append(control)

    deduplicated, seen = [], set()
    for control in controls:
        key = (control.get("kind"), control.get("name"), control.get("form_id"))
        if key not in seen:
            seen.add(key)
            deduplicated.append(control)

    available_vintage_dates = sorted({
        str(option.get("value") or option.get("text") or "").strip()
        for control in deduplicated
        if control.get("kind") == "select" and "selected_vintage_dates" in control.get("name", "").lower()
        for option in control.get("options", [])
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(option.get("value") or option.get("text") or "").strip())
    })
    params, chosen = {}, []
    output_ok = file_ok = False
    for control in deduplicated:
        name = control.get("name", "").strip()
        if not name:
            continue
        # Empty text fields are successful HTML form controls and must be
        # submitted. Only the unselected vintage-date multi-select is omitted.
        if "vintage" in name.lower() and control["kind"] == "select":
            continue
        if control["kind"] == "input":
            if control["type"] not in {"file", "reset", "button"} and (control["type"] not in {"checkbox", "radio"} or control["checked"]):
                value = control.get("value", "")
                if control["type"] == "submit" and not value:
                    value = control.get("text", "")
                params[name] = value
                if control["type"] == "submit":
                    chosen.append({"name": name, "value": str(value), "label": str(control.get("text") or value).strip()[:100]})
            continue
        options = control["options"]
        normalized = [_normalized_option_text(option["text"]) for option in options]
        if any("observations initial release only" in value for value in normalized):
            option = next(option for option, value in zip(options, normalized) if "observations initial release only" in value)
            output_ok = True
        elif any("zipped tab delimited text" in value for value in normalized):
            option = next(option for option, value in zip(options, normalized) if "zipped tab delimited text" in value)
            file_ok = True
        elif any("zipped csv" in value for value in normalized):
            option = next(option for option, value in zip(options, normalized) if "zipped csv" in value)
            file_ok = True
        elif any("zipped excel" in value for value in normalized):
            option = next(option for option, value in zip(options, normalized) if "zipped excel" in value)
            file_ok = True
        elif "vintage" in name.lower():
            continue
        elif not options:
            continue
        else:
            option = next((option for option in options if option["selected"]), options[0])
        value = option["value"] if option["value"] is not None else str(option["text"]).strip()
        params[name] = str(value)
        chosen.append({"name": name, "value": str(value), "label": str(option["text"]).strip()[:100]})

    for name in list(params):
        normalized_name = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        if normalized_name in {"observation_start", "observationstart", "cosd", "start_date"} or normalized_name.endswith("obs_start_date"):
            params[name] = START_DATE
        elif normalized_name in {"observation_end", "observationend", "coed", "end_date"} or normalized_name.endswith("obs_end_date"):
            params[name] = END_DATE

    if not output_ok or not file_ok:
        diagnostic = summarize_download_form(payload, page_url)
        raise ValueError("ALFRED form did not expose both initial-release-only and zipped file options; structure=" + json.dumps(diagnostic, sort_keys=True))
    method = form["method"]
    if method not in {"GET", "POST"}:
        raise ValueError(f"unsupported form method: {method}")
    return {
        "action": resolve_form_action(page_url, form["action"]),
        "method": method,
        "params": params,
        "selected_controls": chosen,
        "available_vintage_dates": available_vintage_dates,
        "form_structure": summarize_download_form(payload, page_url),
    }


def fetch_request(url: str, timeout: int, data: bytes | None = None, headers: dict | None = None) -> FetchResult:
    request_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        request_headers.update(headers)
    request = Request(url, data=data, headers=request_headers, method="POST" if data is not None else "GET")
    try:
        with OPENER.open(request, timeout=timeout) as response:
            return FetchResult(response.read(), int(response.status), dict(response.headers.items()), response.geturl())
    except Exception as exc:
        status = getattr(exc, "code", 0) or 0
        if status:
            body = exc.read() if hasattr(exc, "read") else b""
            return FetchResult(body, int(status), dict(getattr(exc, "headers", {}).items()), getattr(exc, "geturl", lambda: url)())
        raise


def parse_units(payload: bytes) -> list[dict]:
    text = html_to_text(payload)
    # The current ALFRED series page renders unit history as a three-column
    # table (unit, start date, end date). The shared HTML-to-text parser
    # collapses table cells to spaces, so the dates are adjacent without "to".
    # Retain support for older prose-style pages that used an explicit "to".
    pattern = re.compile(
        r"\b(Billions|Millions)\s+of\s+(?:U\.S\.\s*)?Dollars\s+"
        r"(\d{4}-\d{2}-\d{2})\s+(?:to\s+)?(\d{4}-\d{2}-\d{2})\b",
        re.I,
    )
    periods = []
    for m in pattern.finditer(text):
        unit = m.group(1).lower()
        start, end = m.group(2), m.group(3)
        if date.fromisoformat(start) > date.fromisoformat(end):
            raise ValueError(f"invalid WRESBAL unit-history range: {start} to {end}")
        periods.append({
            "unit": unit,
            "start": start,
            "end": end,
            "scale_to_millions": 1000 if unit == "billions" else 1,
        })
    periods.sort(key=lambda period: period["start"])
    for previous, current in zip(periods, periods[1:]):
        if date.fromisoformat(current["start"]) <= date.fromisoformat(previous["end"]):
            raise ValueError("overlapping WRESBAL unit-history ranges on the ALFRED series page")
    if not periods:
        raise ValueError("WRESBAL unit-history rows were not found on the ALFRED series page")
    return periods


def scale_for(vintage_date: str, periods: list[dict]) -> int | None:
    v = date.fromisoformat(vintage_date)
    for p in periods:
        if date.fromisoformat(p["start"]) <= v <= date.fromisoformat(p["end"]):
            return int(p["scale_to_millions"])
    return None


def summarize_download_response(response: FetchResult) -> dict:
    content_type = next(
        (value for key, value in response.headers.items() if key.lower() == "content-type"),
        None,
    )
    content_disposition = next(
        (value for key, value in response.headers.items() if key.lower() == "content-disposition"),
        None,
    )
    is_zip = zipfile.is_zipfile(io.BytesIO(response.body))
    result = {
        "http_status": response.status,
        "content_type": content_type,
        "content_disposition": content_disposition,
        "final_url": response.final_url,
        "bytes": len(response.body),
        "sha256": hashlib.sha256(response.body).hexdigest(),
        "is_zip": is_zip,
    }
    if not is_zip and (
        (content_type and "html" in content_type.lower())
        or response.body.lstrip().lower().startswith((b"<!doctype html", b"<html"))
    ):
        page = summarize_download_form(response.body, response.final_url or DOWNLOAD_PAGE)
        result["html_diagnostic"] = {
            "challenge_markers": page["challenge_markers"],
            "form_count": page["form_count"],
            "visible_text_excerpt": html_to_text(response.body)[:2000],
        }
    return result


def parse_download(payload: bytes) -> tuple[bytes, bytes | None, list[str]]:
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        raise ValueError("ALFRED did not return the documented zipped initial-release file")
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        names = z.namelist()
        data_names = [n for n in names if n.lower().endswith((".txt", ".tsv", ".csv")) and "readme" not in n.lower() and not n.endswith("/")]
        if len(data_names) != 1:
            raise ValueError(f"expected one ALFRED data file, found {len(data_names)}")
        readme_name = next((n for n in names if "readme" in n.lower()), None)
        return z.read(data_names[0]), z.read(readme_name) if readme_name else None, names


def parse_initial_release_rows(payload: bytes) -> tuple[list[dict], list[str]]:
    text = payload.decode("utf-8-sig", errors="replace")
    first = next((line for line in text.splitlines() if line.strip()), "")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in first else ",")
    if not reader.fieldnames:
        raise ValueError("initial-release file has no header")
    keys = {re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_"): h for h in reader.fieldnames}
    # ALFRED's live output_type=4 CSV names the observation-period key
    # period_start_date; normalize it to observation_date and let the pinned
    # H.4.1 date crosswalk reject any incompatible period convention.
    date_key = next((keys[k] for k in ("observation_date", "period_start_date", "date") if k in keys), None)
    value_key = next((keys[k] for k in ("wresbal", "value") if k in keys), None)
    vintage_key = next((keys[k] for k in ("realtime_start_date", "realtime_start", "realtime_startdate") if k in keys), None)
    if not date_key or not value_key or not vintage_key:
        raise ValueError(f"initial-release file lacks date, WRESBAL and realtime_start_date columns: {reader.fieldnames}")
    rows = []
    for raw in reader:
        obs, vintage = str(raw.get(date_key, "")).strip(), str(raw.get(vintage_key, "")).strip()
        if not obs:
            continue
        date.fromisoformat(obs)
        date.fromisoformat(vintage)
        value_text = str(raw.get(value_key, "")).strip().replace(",", "")
        try:
            value = None if value_text in {"", ".", "NA"} else Decimal(value_text)
        except InvalidOperation as exc:
            raise ValueError(f"invalid WRESBAL value for observation_date {obs}: {value_text!r}") from exc
        if value is not None and not value.is_finite():
            raise ValueError(f"non-finite WRESBAL value for observation_date {obs}: {value_text!r}")
        rows.append({"observation_date": obs, "realtime_start_date": vintage, "value": value})
    return rows, list(reader.fieldnames)


def reconcile(rows: list[dict], manifest: dict, periods: list[dict]) -> dict:
    expected = {
        str(p["week_ended"]): {
            "release_date": str(p["release_date"]),
            "current_millions": int(p["fields"]["reserve_balances"]),
        }
        for p in manifest["release_pages"]
    }
    by_date: dict[str, list[dict]] = {}
    for row in rows:
        if row["observation_date"] in expected:
            by_date.setdefault(row["observation_date"], []).append(row)
    duplicates = sorted(k for k, v in by_date.items() if len(v) != 1)
    missing = sorted(set(expected) - set(by_date))
    date_matches = 0
    alfred_later_count = 0
    official_later_count = 0
    max_conservative_delay_days = 0
    missing_values, non_finite_values, invalid_values, unknown_units = [], [], [], []
    current_matches = 0
    date_mismatches, value_mismatches = [], []
    availability_records = []
    for obs, items in by_date.items():
        if len(items) != 1:
            continue
        row = items[0]
        official_date = date.fromisoformat(expected[obs]["release_date"])
        alfred_date = date.fromisoformat(row["realtime_start_date"])
        effective_date = max(official_date, alfred_date)
        delta_days = (alfred_date - official_date).days
        if delta_days == 0:
            date_matches += 1
        else:
            date_mismatches.append({
                "observation_date": obs,
                "alfred_date": alfred_date.isoformat(),
                "official_release_date": official_date.isoformat(),
                "effective_availability_date": effective_date.isoformat(),
                "alfred_minus_official_days": delta_days,
            })
        if delta_days > 0:
            alfred_later_count += 1
        elif delta_days < 0:
            official_later_count += 1
        max_conservative_delay_days = max(max_conservative_delay_days, abs(delta_days))
        availability_records.append({
            "observation_date": obs,
            "official_release_date": official_date.isoformat(),
            "alfred_realtime_start_date": alfred_date.isoformat(),
            "effective_availability_date": effective_date.isoformat(),
        })
        if row["value"] is None:
            missing_values.append(obs)
            continue
        try:
            value = Decimal(str(row["value"]))
        except InvalidOperation:
            invalid_values.append(obs)
            continue
        if not value.is_finite():
            non_finite_values.append(obs)
            continue
        # ALFRED labels these unit-history intervals as "Release Dates".
        # Select the scale using realtime_start_date, not observation_date.
        scale = scale_for(row["realtime_start_date"], periods)
        if scale is None:
            unknown_units.append(obs)
            continue
        normalized = value * scale
        current_value = Decimal(expected[obs]["current_millions"])
        if normalized == current_value:
            current_matches += 1
        elif len(value_mismatches) < 25:
            difference = normalized - current_value
            value_mismatches.append({
                "observation_date": obs,
                "alfred_initial_millions": float(normalized),
                "current_archive_millions": expected[obs]["current_millions"],
                "difference_millions": float(difference),
            })
    full = (
        bool(expected)
        and not missing
        and not duplicates
        and not missing_values
        and not non_finite_values
        and not invalid_values
        and not unknown_units
        and len(availability_records) == len(expected)
    )
    unique_present = len(by_date) - len(duplicates)
    return {
        "expected_h41_observations": len(expected),
        "unique_present_observations": unique_present,
        "missing_observation_dates": missing,
        "duplicate_observation_dates": duplicates,
        "missing_values": missing_values,
        "non_finite_values": non_finite_values,
        "invalid_values": invalid_values,
        "unknown_unit_dates": unknown_units,
        "first_release_date_matches": date_matches,
        "first_release_date_mismatch_count": len(date_mismatches),
        "first_release_date_mismatches": date_mismatches[:25],
        "conservative_availability_date_policy": "max(official_h41_release_date, alfred_realtime_start_date)",
        "conservative_availability_date_alfred_later_count": alfred_later_count,
        "conservative_availability_date_official_later_count": official_later_count,
        "conservative_availability_date_max_delay_days": max_conservative_delay_days,
        "conservative_availability_date_mismatches": date_mismatches[:25],
        "conservative_availability_date_audit_count": len(availability_records),
        "current_archive_exact_value_matches": current_matches,
        "current_archive_value_mismatch_count": max(
            0,
            unique_present - current_matches - len(missing_values)
            - len(non_finite_values) - len(invalid_values) - len(unknown_units),
        ),
        "current_archive_value_mismatches_sample": value_mismatches,
        "full_observation_and_conservative_availability_coverage": full,
    }


def eligible_vintage_dates(vintage_dates: list[str], as_of_date: date) -> list[str]:
    """Return every unique valid ALFRED vintage date available by the as-of date."""
    eligible = set()
    for value in vintage_dates:
        try:
            candidate = date.fromisoformat(value)
        except ValueError:
            continue
        if candidate <= as_of_date:
            eligible.add(candidate)
    if not eligible:
        raise ValueError(f"ALFRED exposed no valid vintage date on or before {as_of_date.isoformat()}")
    return [value.isoformat() for value in sorted(eligible)]


def latest_available_vintage_date(vintage_dates: list[str], as_of_date: date) -> str:
    """Choose the latest vintage option available by the preflight date."""
    return eligible_vintage_dates(vintage_dates, as_of_date)[-1]


def run_preflight(*, output_path, download_output_path, run_id, source_sha, source_comment_id, source_control_pr, source_actor, github_sha, manifest_path=SOURCE_MANIFEST, fetcher: Callable = fetch_request, now=None) -> dict:
    current_time_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    result = {
        "candidate_id": CANDIDATE_ID, "series_id": SERIES_ID, "run_id": str(run_id),
        "source_sha": source_sha, "github_sha": github_sha, "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr, "source_actor": source_actor,
        "retrieved_at_utc": current_time_utc.isoformat().replace("+00:00", "Z"),
        "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED", "feature_source_acceptance": "NOT_ACCEPTED",
        "checked_out_commit_sha": github_sha, "download_form_probe": None,
        "errors": [], "source_urls": {"download_form": DOWNLOAD_PAGE, "series_page": SERIES_PAGE, "official_h41_archive": "https://www.federalreserve.gov/releases/h41/default.htm", "pinned_manifest": str(manifest_path)},
        "limitations": [
            "The feature is a weekly average of daily figures, not a Wednesday point-in-time balance.",
            "Differences from the current official archive may reflect revisions; initial-release values must not be overwritten with current values.",
            "ALFRED release dates can differ from the official H.4.1 release page; effective availability is conservatively the later of the two dates.",
            "Release-date metadata is date-only for most observations and does not establish intraday availability.",
            "SOFR target-vintage/calendar alignment and incremental forecasting novelty remain separate admission gates.",
        ],
    }
    try:
        validate_provenance(source_comment_id, source_control_pr, source_actor, source_sha, github_sha)
        manifest_bytes = Path(manifest_path).read_bytes()
        manifest = json.loads(manifest_bytes.decode("utf-8"))
        if manifest.get("execution_status") != "COMPLETED" or manifest.get("release_summary", {}).get("failed_release_pages") != 0:
            raise ValueError("pinned H.4.1 manifest is incomplete or contains failed pages")
        if len(manifest.get("release_pages", [])) != int(manifest.get("release_summary", {}).get("parsed_releases", -1)):
            raise ValueError("pinned H.4.1 release count is inconsistent")

        form_response = fetcher(DOWNLOAD_PAGE, 30, None, {"Referer": SERIES_PAGE})
        result["download_form_probe"] = {
            "http_status": form_response.status,
            "content_type": next((value for key, value in form_response.headers.items() if key.lower() == "content-type"), None),
            "final_url": form_response.final_url,
            "bytes": len(form_response.body),
            "sha256": hashlib.sha256(form_response.body).hexdigest(),
            "structure": summarize_download_form(form_response.body, form_response.final_url or DOWNLOAD_PAGE),
        }
        if form_response.status != 200 or not form_response.body:
            raise RuntimeError(f"ALFRED download form HTTP {form_response.status}")
        form = parse_download_form(form_response.body, form_response.final_url or DOWNLOAD_PAGE)
        series_response = fetcher(SERIES_PAGE, 30, None, {"Referer": DOWNLOAD_PAGE})
        if series_response.status != 200 or not series_response.body:
            raise RuntimeError(f"ALFRED series page HTTP {series_response.status}")
        periods = parse_units(series_response.body)

        params = dict(form["params"])
        selected_vintage_dates = eligible_vintage_dates(
            form["available_vintage_dates"], current_time_utc.date()
        )
        # Output type 4 is scoped to the selected vintage dates: selecting only
        # the latest date returns only the observations first released on that
        # date. Select every available date so the response can cover the full
        # initial-release history, then let the pinned H.4.1 crosswalk verify it.
        params["form[selected_vintage_dates][]"] = selected_vintage_dates
        params.setdefault("form[entered_vintage_dates]", "")
        selected_vintage_dates_sha256 = hashlib.sha256(
            "\n".join(selected_vintage_dates).encode("utf-8")
        ).hexdigest()
        form["selected_controls"].append({
            "name": "form[selected_vintage_dates][]",
            "value_count": len(selected_vintage_dates),
            "value_sha256": selected_vintage_dates_sha256,
            "label": "All available vintage dates through preflight date",
        })
        result["download_request_probe"] = {
            "method": form["method"],
            "selected_vintage_date": selected_vintage_dates[-1],
            "selected_vintage_date_count": len(selected_vintage_dates),
            "selected_vintage_date_first": selected_vintage_dates[0],
            "selected_vintage_date_last": selected_vintage_dates[-1],
            "selected_vintage_dates_sha256": selected_vintage_dates_sha256,
            "available_vintage_date_count": len(form["available_vintage_dates"]),
            "action_path": urlsplit(form["action"]).path,
            "action_query": dict(parse_qsl(urlsplit(form["action"]).query, keep_blank_values=True)),
            "parameter_names": sorted(params),
            "selected_controls": form["selected_controls"],
            "observation_start": next((
                value for name, value in params.items()
                if re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_").endswith("obs_start_date")
            ), None),
            "observation_end": next((
                value for name, value in params.items()
                if re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_").endswith("obs_end_date")
            ), None),
        }
        if form["method"] == "GET":
            parts = urlsplit(form["action"])
            query = list(parse_qsl(parts.query, keep_blank_values=True)) + list(params.items())
            download_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment))
            download_response = fetcher(download_url, 90, None, {"Referer": DOWNLOAD_PAGE, "Accept": "application/zip, application/octet-stream, */*"})
        else:
            download_response = fetcher(
                form["action"],
                90,
                urlencode(params, doseq=True).encode(),
                {
                    "Referer": DOWNLOAD_PAGE,
                    "Origin": "https://alfred.stlouisfed.org",
                    "Accept": "application/zip, application/octet-stream, */*",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
        result["download_response_probe"] = summarize_download_response(download_response)
        if download_response.status != 200 or not download_response.body:
            raise RuntimeError(
                f"ALFRED initial-release download HTTP {download_response.status}; "
                f"content_type={result['download_response_probe']['content_type']!r}; "
                f"bytes={result['download_response_probe']['bytes']}"
            )
        if not result["download_response_probe"]["is_zip"]:
            raise ValueError(
                "ALFRED initial-release response was not a ZIP; "
                f"content_type={result['download_response_probe']['content_type']!r}; "
                f"final_url={result['download_response_probe']['final_url']!r}; "
                f"diagnostic={result['download_response_probe'].get('html_diagnostic', {})}"
            )
        # Preserve a verified source ZIP before parsing it. If a later schema or
        # reconciliation gate fails, the exact response remains available in the
        # bounded Actions artifact for diagnosis without another live request.
        download_path = Path(download_output_path)
        download_path.parent.mkdir(parents=True, exist_ok=True)
        download_path.write_bytes(download_response.body)

        data_payload, readme_payload, members = parse_download(download_response.body)
        rows, headers = parse_initial_release_rows(data_payload)
        counts = reconcile(rows, manifest, periods)

        result.update({
            "execution_status": "COMPLETED",
            "form": {"action": form["action"], "method": form["method"], "selected_controls": form["selected_controls"], "parameter_names": sorted(params), "sha256": hashlib.sha256(form_response.body).hexdigest()},
            "series_page": {"sha256": hashlib.sha256(series_response.body).hexdigest(), "unit_periods": periods},
            "download": {"http_status": download_response.status, "content_type": download_response.headers.get("Content-Type"), "final_url": download_response.final_url, "bytes": len(download_response.body), "sha256": hashlib.sha256(download_response.body).hexdigest(), "archive_members": members, "data_file_sha256": hashlib.sha256(data_payload).hexdigest(), "readme_sha256": hashlib.sha256(readme_payload).hexdigest() if readme_payload else None, "artifact_path": str(download_path)},
            "data": {"total_initial_release_rows": len(rows), "columns": headers, **counts},
            "pinned_h41_manifest": {"sha256": hashlib.sha256(manifest_bytes).hexdigest(), "release_count": len(manifest["release_pages"]), "pdf_crosscheck_count": manifest.get("release_summary", {}).get("pdf_crosscheck_count"), "source_commit_sha": manifest.get("source_commit_sha")},
        })
        if counts["full_observation_and_conservative_availability_coverage"]:
            result["feature_source_acceptance"] = "PROVISIONAL_ACCEPTED"
            result["source_acceptance_reasons"] = [
                "ALFRED's initial-release-only output supplied one finite value for every pinned H.4.1 weekly observation.",
                f"{counts['first_release_date_mismatch_count']} ALFRED release-date metadata discrepancies were retained; effective availability is conservatively set to the later of the official H.4.1 release date and ALFRED realtime_start_date.",
                "ALFRED explicitly labels its unit-history intervals as Release Dates; values were normalized using realtime_start_date.",
                "The feature source is accepted provisionally at date-level only; intraday availability, SOFR target-vintage/calendar alignment and incremental novelty remain separate gates.",
                "The overall hypothesis remains unadmitted; no model or backtest is authorized by this source preflight.",
            ]
        else:
            result["source_acceptance_reasons"] = ["ALFRED initial-release observations, finite values, unit history or conservative availability dates did not reconcile completely to the pinned official H.4.1 archive."]
    except Exception as exc:
        result["errors"].append({"stage": "alfred_initial_release_preflight", "error": f"{type(exc).__name__}: {exc}"})
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main():
    p = argparse.ArgumentParser()
    for arg in ("output", "download-output", "run-id", "source-sha", "source-comment-id", "source-control-pr", "source-actor", "github-sha"):
        p.add_argument("--" + arg, required=True)
    p.add_argument("--manifest", default=str(SOURCE_MANIFEST))
    a = p.parse_args()
    result = run_preflight(
        output_path=a.output, download_output_path=a.download_output, run_id=a.run_id,
        source_sha=a.source_sha, source_comment_id=a.source_comment_id, source_control_pr=a.source_control_pr,
        source_actor=a.source_actor, github_sha=a.github_sha, manifest_path=a.manifest,
    )
    print(json.dumps({k: result.get(k) for k in ("execution_status", "source_acceptance", "feature_source_acceptance", "errors", "data")}, indent=2))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
