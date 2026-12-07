#!/usr/bin/env python3
"""Reconcile MEXC announcement-derived events with dated MEXC catalogue snapshots."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import pathlib
from typing import Any


class ReconciliationError(RuntimeError):
    """The event/snapshot evidence could not be reconciled safely."""


def parse_utc(value: str) -> dt.datetime:
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError) as exc:
        raise ReconciliationError(f"invalid ISO-8601 timestamp: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ReconciliationError(f"timestamp is not explicitly UTC: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def iso_utc(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def write_gzip_jsonl(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
        for row in rows
    ).encode("utf-8")
    path.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))


def read_gzip_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return [json.loads(line) for line in stream if line.strip()]
    except (OSError, EOFError, json.JSONDecodeError) as exc:
        raise ReconciliationError(f"cannot read {path}: {exc}") from exc


def load_snapshots(directory: pathlib.Path) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]], list[dict[str, Any]]]:
    paths = sorted(directory.glob("*.jsonl.gz"))
    if not paths:
        raise ReconciliationError(f"no compressed JSONL universe snapshots found in {directory}")
    observations: dict[str, list[dict[str, Any]]] = {}
    manifest_rows: list[dict[str, Any]] = []
    for path in paths:
        rows = read_gzip_jsonl(path)
        if not rows or rows[0].get("record_type") != "snapshot_header":
            raise ReconciliationError(f"{path}: first JSONL row is not a snapshot_header")
        header = rows[0]
        observed_at = header.get("observed_at_utc")
        parse_utc(observed_at)
        manifest_rows.append({
            "path": str(path),
            "sha256": file_sha256(path),
            "snapshot_id": header.get("snapshot_id"),
            "observed_at_utc": observed_at,
            "instrument_records": len(rows) - 1,
        })
        seen: set[str] = set()
        for row in rows[1:]:
            if row.get("record_type") != "instrument":
                raise ReconciliationError(f"{path}: unknown row type {row.get('record_type')!r}")
            symbol = row.get("symbol")
            if not isinstance(symbol, str) or not symbol:
                raise ReconciliationError(f"{path}: instrument row lacks a symbol")
            if symbol in seen:
                raise ReconciliationError(f"{path}: duplicate symbol {symbol}")
            seen.add(symbol)
            future_type = row.get("future_type")
            state = row.get("state")
            observations.setdefault(symbol, []).append({
                "snapshot_id": header.get("snapshot_id"),
                "observed_at_utc": observed_at,
                "future_type": future_type,
                "future_type_label": row.get("future_type_label"),
                "state": state,
                "state_label": row.get("state_label"),
                "opening_time_utc": row.get("opening_time_utc"),
                "opening_time_ms": row.get("opening_time_ms"),
                "base_coin": row.get("base_coin"),
                "quote_coin": row.get("quote_coin"),
                "settle_coin": row.get("settle_coin"),
            })
    for symbol in observations:
        observations[symbol].sort(key=lambda row: parse_utc(row["observed_at_utc"]))
    manifest_rows.sort(key=lambda row: parse_utc(row["observed_at_utc"]))
    return observations, manifest_rows, paths


def load_confirmed_pair_events(path: pathlib.Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    article_rows = read_gzip_jsonl(path)
    events: list[dict[str, Any]] = []
    excluded_or_reviewed: list[dict[str, Any]] = []
    for article in article_rows:
        status = article.get("review_status")
        if status != "PRIMARY_SOURCE_EVENT_PARSED":
            excluded_or_reviewed.append({
                "article_url": article.get("article_url"),
                "article_title": article.get("article_title_from_index"),
                "review_status": status,
                "review_reasons": article.get("review_reasons", []),
            })
            continue
        if article.get("event_time_precision") != "MINUTE":
            raise ReconciliationError(
                f"{article.get('article_url')}: accepted article lacks minute-precision event time"
            )
        event_time = article.get("event_time_utc")
        parse_utc(event_time)
        event_type = article.get("event_type")
        if event_type not in ("LISTING", "DELISTING"):
            raise ReconciliationError(f"{article.get('article_url')}: invalid event type {event_type!r}")
        for pair in article.get("pairs", []):
            symbol = pair.get("candidate_mexc_symbol")
            if not isinstance(symbol, str) or not symbol or "_" not in symbol:
                excluded_or_reviewed.append({
                    "article_url": article.get("article_url"),
                    "article_title": article.get("article_title_from_index"),
                    "review_status": "REVIEW_REQUIRED_SYMBOL_NORMALIZATION",
                    "pair_as_published": pair.get("pair_as_published"),
                })
                continue
            events.append({
                "symbol": symbol,
                "pair_as_published": pair.get("pair_as_published"),
                "base_asset": pair.get("base_asset"),
                "quote_asset": pair.get("quote_asset"),
                "event_type": event_type,
                "event_time_utc": event_time,
                "event_time_precision": article.get("event_time_precision"),
                "event_time_source": article.get("event_time_source"),
                "pair_extraction_source": pair.get("pair_extraction_source"),
                "article_url": article.get("article_url"),
                "article_title": article.get("article_title_from_index"),
                "article_published_at_utc": article.get("article_published_at_utc"),
                "candidate_type_from_index": article.get("candidate_type_from_index"),
            })
    return events, excluded_or_reviewed


def deduplicate_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], dict[str, Any]] = {}
    for event in events:
        key = (event["symbol"], event["event_type"], event["event_time_utc"])
        existing = grouped.get(key)
        if existing is None:
            grouped[key] = {**event, "source_urls": [event["article_url"]], "source_titles": [event["article_title"]]}
        else:
            if existing["pair_as_published"] != event["pair_as_published"]:
                raise ReconciliationError(f"conflicting pair source strings for duplicate event {key}")
            if event["article_url"] not in existing["source_urls"]:
                existing["source_urls"].append(event["article_url"])
            if event["article_title"] not in existing["source_titles"]:
                existing["source_titles"].append(event["article_title"])
    result = list(grouped.values())
    result.sort(key=lambda row: (row["symbol"], parse_utc(row["event_time_utc"]), row["event_type"]))
    return result


def compare_opening_time(event: dict[str, Any], observations: list[dict[str, Any]]) -> dict[str, Any]:
    listing = [row for row in observations if row.get("opening_time_utc")]
    if not listing:
        return {"opening_time_comparison": "UNKNOWN_NO_OPENING_TIME_IN_SNAPSHOTS", "opening_time_delta_seconds": None}
    deltas = []
    for row in listing:
        delta = abs((parse_utc(row["opening_time_utc"]) - parse_utc(event["event_time_utc"])).total_seconds())
        deltas.append(delta)
    best = min(deltas)
    if best <= 60:
        status = "MATCH_WITHIN_60_SECONDS"
    elif best <= 3600:
        status = "CLOSE_WITHIN_1_HOUR"
    else:
        status = "DISAGREEMENT_OVER_1_HOUR"
    return {"opening_time_comparison": status, "opening_time_delta_seconds": best}


def reconcile_events(
    events: list[dict[str, Any]],
    observations_by_symbol: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    deduped = deduplicate_events(events)
    reconciled: list[dict[str, Any]] = []
    by_symbol: dict[str, list[dict[str, Any]]] = {}
    for event in deduped:
        symbol = event["symbol"]
        observations = observations_by_symbol.get(symbol, [])
        event_time = parse_utc(event["event_time_utc"])
        pre_event = [
            row for row in observations
            if parse_utc(row["observed_at_utc"]) < event_time
        ]
        post_event = [
            row for row in observations
            if parse_utc(row["observed_at_utc"]) >= event_time
        ]
        if event["event_type"] == "LISTING":
            relevant = post_event
            if relevant:
                future_types = {row.get("future_type") for row in relevant}
                snapshot_side = "POST_EVENT"
                if future_types == {1}:
                    snapshot_status = "MATCHED_PERPETUAL_AFTER_LISTING_EVENT"
                elif 1 in future_types:
                    snapshot_status = "MIXED_PRODUCT_TYPES_AFTER_LISTING_EVENT"
                else:
                    snapshot_status = "PRODUCT_TYPE_CONFLICT_AFTER_LISTING_EVENT"
            elif pre_event:
                relevant = []
                snapshot_side = "PRE_EVENT_ONLY"
                snapshot_status = "PRE_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_LISTING"
            else:
                relevant = []
                snapshot_side = "NO_EVENT_SIDE_OBSERVATION"
                snapshot_status = "NO_MATCH_IN_RETAINED_SNAPSHOTS"
        else:
            relevant = pre_event
            if relevant:
                future_types = {row.get("future_type") for row in relevant}
                snapshot_side = "PRE_EVENT"
                if future_types == {1}:
                    snapshot_status = "MATCHED_PERPETUAL_BEFORE_DELISTING_EVENT"
                elif 1 in future_types:
                    snapshot_status = "MIXED_PRODUCT_TYPES_BEFORE_DELISTING_EVENT"
                else:
                    snapshot_status = "PRODUCT_TYPE_CONFLICT_BEFORE_DELISTING_EVENT"
            elif post_event:
                relevant = []
                snapshot_side = "POST_EVENT_ONLY"
                snapshot_status = "POST_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_DELISTING"
            else:
                relevant = []
                snapshot_side = "NO_EVENT_SIDE_OBSERVATION"
                snapshot_status = "NO_MATCH_IN_RETAINED_SNAPSHOTS"
        latest = observations[-1] if observations else None
        prior_delisting = (
            event["event_type"] == "LISTING"
            and any(
                other["symbol"] == symbol
                and other["event_type"] == "DELISTING"
                and parse_utc(other["event_time_utc"]) < parse_utc(event["event_time_utc"])
                for other in deduped
            )
        )
        if event["event_type"] != "LISTING":
            opening = {
                "opening_time_comparison": "NOT_APPLICABLE_TO_DELISTING_EVENT",
                "opening_time_delta_seconds": None,
            }
        elif prior_delisting:
            opening = {
                "opening_time_comparison": "NOT_APPLICABLE_TO_RELISTING_ORIGINAL_OPENING_TIME",
                "opening_time_delta_seconds": None,
            }
        else:
            opening = compare_opening_time(event, relevant)
        row = {
            "is_relisting_after_observed_delisting": prior_delisting,
            **event,
            "snapshot_reconciliation": snapshot_status,
            "snapshot_evidence_side": snapshot_side,
            "snapshot_observation_count": len(observations),
            "event_relevant_snapshot_count": len(relevant),
            "latest_snapshot_id": latest.get("snapshot_id") if latest else None,
            "latest_snapshot_observed_at_utc": latest.get("observed_at_utc") if latest else None,
            "latest_snapshot_state": latest.get("state") if latest else None,
            "latest_snapshot_state_label": latest.get("state_label") if latest else None,
            "opening_time_comparison": opening["opening_time_comparison"],
            "opening_time_delta_seconds": opening["opening_time_delta_seconds"],
            "historical_eligibility_status": "EVENT_EVIDENCE_ONLY; COMPLETE_HISTORY_NOT_ESTABLISHED",
        }
        reconciled.append(row)
        by_symbol.setdefault(symbol, []).append(row)

    intervals: list[dict[str, Any]] = []
    coverage: list[dict[str, Any]] = []
    for symbol, symbol_events in sorted(by_symbol.items()):
        symbol_events.sort(key=lambda row: (parse_utc(row["event_time_utc"]), row["event_type"]))
        open_listing: dict[str, Any] | None = None
        sequence_issues: list[str] = []
        sequence_notes: list[str] = []
        symbol_intervals: list[dict[str, Any]] = []
        for event in symbol_events:
            if event["event_type"] == "LISTING":
                if open_listing is not None:
                    sequence_notes.append(
                        f"MULTIPLE_LISTINGS_WITHOUT_INTERVENING_DELISTING at {event['event_time_utc']}"
                    )
                    continue
                open_listing = event
            elif event["event_type"] == "DELISTING":
                if open_listing is None:
                    symbol_intervals.append({
                        "symbol": symbol,
                        "interval_start_utc": None,
                        "interval_end_utc": event["event_time_utc"],
                        "left_censored": True,
                        "right_censored": False,
                        "interval_status": "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING",
                        "listing_source_urls": [],
                        "delisting_source_urls": event["source_urls"],
                    })
                    sequence_notes.append(
                        f"LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING at {event['event_time_utc']}"
                    )
                    continue
                if parse_utc(event["event_time_utc"]) <= parse_utc(open_listing["event_time_utc"]):
                    sequence_issues.append(f"DELISTING_NOT_AFTER_LISTING at {event['event_time_utc']}")
                    continue
                symbol_intervals.append({
                    "symbol": symbol,
                    "interval_start_utc": open_listing["event_time_utc"],
                    "interval_end_utc": event["event_time_utc"],
                    "left_censored": False,
                    "right_censored": False,
                    "interval_status": "BOUNDED_BY_ANNOUNCEMENT_EVENTS",
                    "listing_source_urls": open_listing["source_urls"],
                    "delisting_source_urls": event["source_urls"],
                })
                open_listing = None
        if open_listing is not None:
            symbol_intervals.append({
                "symbol": symbol,
                "interval_start_utc": open_listing["event_time_utc"],
                "interval_end_utc": None,
                "left_censored": False,
                "right_censored": True,
                "interval_status": "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET",
                "listing_source_urls": open_listing["source_urls"],
                "delisting_source_urls": [],
            })
        intervals.extend(symbol_intervals)
        latest = symbol_events[-1]
        observations = observations_by_symbol.get(symbol, [])
        statuses = {row["interval_status"] for row in symbol_intervals}
        if sequence_issues:
            sequence_status = "CONFLICTS"
        elif "MULTIPLE_LISTINGS_WITHOUT_INTERVENING_DELISTING" in " ".join(sequence_notes):
            sequence_status = "AMBIGUOUS_EVENT_SEQUENCE"
        elif (
            "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING" in statuses
            and "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET" in statuses
        ):
            sequence_status = "CENSORED_BOTH_SIDES"
        elif "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING" in statuses:
            sequence_status = "LEFT_CENSORED"
        elif "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET" in statuses:
            sequence_status = "RIGHT_CENSORED"
        else:
            sequence_status = "CONSISTENT_WITHIN_OBSERVED_EVENTS"
        coverage.append({
            "symbol": symbol,
            "distinct_events": len(symbol_events),
            "listing_events": sum(row["event_type"] == "LISTING" for row in symbol_events),
            "delisting_events": sum(row["event_type"] == "DELISTING" for row in symbol_events),
            "eligibility_intervals_derived": len(symbol_intervals),
            "sequence_status": sequence_status,
            "sequence_issues": "; ".join(sequence_issues),
            "sequence_notes": "; ".join(sequence_notes),
            "left_censored_intervals": sum(row.get("left_censored") is True for row in symbol_intervals),
            "right_censored_intervals": sum(row.get("right_censored") is True for row in symbol_intervals),
            "bounded_intervals": sum(row["interval_status"] == "BOUNDED_BY_ANNOUNCEMENT_EVENTS" for row in symbol_intervals),
            "snapshot_observation_count": len(observations),
            "latest_snapshot_reconciliation": latest["snapshot_reconciliation"],
            "latest_snapshot_state": latest["latest_snapshot_state"],
            "latest_snapshot_observed_at_utc": latest["latest_snapshot_observed_at_utc"],
            "historical_completeness": "NOT_ESTABLISHED",
        })
    return reconciled, intervals, coverage


def run_reconcile(args: argparse.Namespace) -> int:
    event_path = pathlib.Path(args.events)
    snapshot_dir = pathlib.Path(args.snapshots_dir)
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    observations, snapshot_manifests, snapshot_paths = load_snapshots(snapshot_dir)
    event_rows, unresolved_articles = load_confirmed_pair_events(event_path)
    reconciled, intervals, coverage = reconcile_events(event_rows, observations)

    events_path = output_dir / "reconciled_pair_events.jsonl.gz"
    intervals_path = output_dir / "eligibility_intervals.jsonl.gz"
    coverage_path = output_dir / "symbol_coverage.csv"
    unresolved_path = output_dir / "unresolved_articles.jsonl.gz"
    write_gzip_jsonl(events_path, reconciled)
    write_gzip_jsonl(intervals_path, intervals)
    write_gzip_jsonl(unresolved_path, unresolved_articles)
    fields = sorted({key for row in coverage for key in row})
    with coverage_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(coverage)

    listing_snapshot_matches = sum(row["snapshot_reconciliation"] == "MATCHED_PERPETUAL_AFTER_LISTING_EVENT" for row in reconciled)
    delisting_snapshot_matches = sum(row["snapshot_reconciliation"] == "MATCHED_PERPETUAL_BEFORE_DELISTING_EVENT" for row in reconciled)
    post_event_only_delistings = sum(row["snapshot_reconciliation"] == "POST_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_DELISTING" for row in reconciled)
    pre_event_only_listings = sum(row["snapshot_reconciliation"] == "PRE_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_LISTING" for row in reconciled)
    snapshot_misses = sum(row["snapshot_reconciliation"] == "NO_MATCH_IN_RETAINED_SNAPSHOTS" for row in reconciled)
    product_conflicts = sum("PRODUCT_TYPE_CONFLICT" in row["snapshot_reconciliation"] or "MIXED_PRODUCT_TYPES" in row["snapshot_reconciliation"] for row in reconciled)
    opening_matches = sum(row["opening_time_comparison"] == "MATCH_WITHIN_60_SECONDS" for row in reconciled)
    opening_close = sum(row["opening_time_comparison"] == "CLOSE_WITHIN_1_HOUR" for row in reconciled)
    opening_disagreement = sum(row["opening_time_comparison"] == "DISAGREEMENT_OVER_1_HOUR" for row in reconciled)
    report = {
        "schema_version": 1,
        "task": "MEXC historical eligibility event and snapshot reconciliation",
        "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
        "source_commit_sha": os.getenv("GITHUB_SHA"),
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "events_input": {"path": str(event_path), "sha256": file_sha256(event_path)},
        "snapshot_inputs": snapshot_manifests,
        "confirmed_pair_events_input": len(event_rows),
        "deduplicated_pair_events": len(reconciled),
        "distinct_symbols": len(coverage),
        "eligibility_intervals_derived": len(intervals),
        "interval_status_counts": {
            status: sum(row["interval_status"] == status for row in intervals)
            for status in (
                "BOUNDED_BY_ANNOUNCEMENT_EVENTS",
                "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING",
                "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET",
            )
        },
        "event_sequence_conflict_symbols": sum(row["sequence_status"] == "CONFLICTS" for row in coverage),
        "event_sequence_ambiguous_symbols": sum(row["sequence_status"] == "AMBIGUOUS_EVENT_SEQUENCE" for row in coverage),
        "left_censored_symbols": sum(row["sequence_status"] in ("LEFT_CENSORED", "CENSORED_BOTH_SIDES") for row in coverage),
        "right_censored_symbols": sum(row["sequence_status"] in ("RIGHT_CENSORED", "CENSORED_BOTH_SIDES") for row in coverage),
        "symbols_with_bounded_intervals": sum(row["bounded_intervals"] > 0 for row in coverage),
        "symbols_with_observed_relisting_events": sum(any(
            event["symbol"] == row["symbol"] and event["is_relisting_after_observed_delisting"]
            for event in reconciled
        ) for row in coverage),
        "snapshot_reconciliation": {
            "listing_events_matched_by_post_event_perpetual_snapshot": listing_snapshot_matches,
            "delisting_events_matched_by_pre_event_perpetual_snapshot": delisting_snapshot_matches,
            "post_event_snapshot_only_for_delisting": post_event_only_delistings,
            "pre_event_snapshot_only_for_listing": pre_event_only_listings,
            "event_records_without_relevant_snapshot": snapshot_misses,
            "product_type_conflicts": product_conflicts,
        },
        "opening_time_comparison": {
            "matches_within_60_seconds": opening_matches,
            "close_within_1_hour": opening_close,
            "disagreements_over_1_hour": opening_disagreement,
        },
        "unresolved_or_review_articles": len(unresolved_articles),
        "event_history_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "source_acceptance": "NOT_ESTABLISHED",
        "execution_status": "COMPLETED",
        "limitations": [
            "The announcement API reports a finite index, not a formal guarantee of a complete historical listing/delisting archive.",
            "Only article-level records passed the explicit Futures/product/pair/event-time parser.",
            "A no-match in retained current catalogue snapshots does not prove that a contract never existed or was delisted.",
            "A current snapshot match does not prove the instrument was eligible at every earlier historical time.",
            "An absent delisting announcement yields a right-censored interval, not proof that the contract remains listed.",
            "A delisting without an observed listing yields a left-censored interval, not a fabricated opening time.",
            "OpeningTime comparisons are corroboration only; discrepancies require manual investigation.",
            "This is event/snapshot reconciliation, not an accepted complete historical asset universe.",
        ],
        "outputs": {
            "reconciled_events": {"path": events_path.name, "sha256": file_sha256(events_path), "bytes": events_path.stat().st_size},
            "eligibility_intervals": {"path": intervals_path.name, "sha256": file_sha256(intervals_path), "bytes": intervals_path.stat().st_size},
            "symbol_coverage": {"path": coverage_path.name, "sha256": file_sha256(coverage_path), "bytes": coverage_path.stat().st_size},
            "unresolved_articles": {"path": unresolved_path.name, "sha256": file_sha256(unresolved_path), "bytes": unresolved_path.stat().st_size},
        },
        "snapshot_file_count": len(snapshot_paths),
    }
    write_json(output_dir / "manifest.json", report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    reconcile = sub.add_parser("reconcile", help="join parsed article events to dated universe snapshots")
    reconcile.add_argument("--events", required=True, help="parsed_events.jsonl.gz from article-audit output")
    reconcile.add_argument("--snapshots-dir", required=True, help="directory with dated MEXC universe JSONL.GZ snapshots")
    reconcile.add_argument("--output-dir", default="artifacts/mexc-event-reconciliation")
    reconcile.set_defaults(func=run_reconcile)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ReconciliationError as exc:
        failure = {
            "schema_version": 1,
            "task": "MEXC historical eligibility event and snapshot reconciliation",
            "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
            "source_commit_sha": os.getenv("GITHUB_SHA"),
            "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
            "execution_status": "FAILED_BEFORE_COMPLETION",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "source_acceptance": "NOT_ESTABLISHED",
            "error_class": type(exc).__name__,
            "error": str(exc),
        }
        try:
            output_dir = pathlib.Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            write_json(output_dir / "manifest.json", failure)
        except OSError as write_error:
            failure["failure_manifest_write_error"] = str(write_error)
        print(json.dumps(failure, indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
