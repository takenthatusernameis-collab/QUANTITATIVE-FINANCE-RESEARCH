import csv
import gzip
import json
import pathlib
import tempfile
import unittest

from mexc_historical_eligibility_reconciliation import (
    load_confirmed_pair_events,
    load_snapshots,
    reconcile_events,
    run_reconcile,
)


class MEXCHistoricalEligibilityReconciliationTests(unittest.TestCase):
    def write_snapshot(self, directory, snapshot_id, observed_at, instruments):
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{snapshot_id}.jsonl.gz"
        rows = [
            {
                "record_type": "snapshot_header",
                "snapshot_id": snapshot_id,
                "observed_at_utc": observed_at,
            }
        ]
        for item in instruments:
            rows.append({"record_type": "instrument", **item})
        raw = "".join(json.dumps(row) + "\n" for row in rows).encode("utf-8")
        path.write_bytes(gzip.compress(raw, mtime=0))
        return path

    def write_events(self, path, articles):
        raw = "".join(json.dumps(row) + "\n" for row in articles).encode("utf-8")
        path.write_bytes(gzip.compress(raw, mtime=0))

    def event(self, symbol, event_type, time_utc, url=None):
        url = url or f"https://www.mexc.com/announcements/article/{symbol}-{event_type.lower()}-{time_utc}"
        return {
            "symbol": symbol,
            "pair_as_published": symbol.replace("_", ""),
            "base_asset": symbol.split("_")[0],
            "quote_asset": symbol.split("_")[1],
            "event_type": event_type,
            "event_time_utc": time_utc,
            "event_time_precision": "MINUTE",
            "event_time_source": "EXPLICIT_TITLE_EVENT_TIME",
            "pair_extraction_source": "EXPLICIT_PAIR_IN_TITLE",
            "article_url": url,
            "article_title": f"{event_type} {symbol}",
            "article_published_at_utc": "2026-12-01T00:00:00Z",
            "candidate_type_from_index": "POSSIBLE_FUTURES_LISTING" if event_type == "LISTING" else "POSSIBLE_FUTURES_DELISTING",
            "source_urls": [url],
            "source_titles": [f"{event_type} {symbol}"],
            "review_status": "PRIMARY_SOURCE_EVENT_PARSED",
        }

    def article(self, event_type, time_utc, symbol):
        row = self.event(symbol, event_type, time_utc)
        return {
            "review_status": "PRIMARY_SOURCE_EVENT_PARSED",
            "event_type": event_type,
            "event_time_utc": time_utc,
            "event_time_precision": "MINUTE",
            "event_time_source": "EXPLICIT_TITLE_EVENT_TIME",
            "article_url": row["article_url"],
            "article_title_from_index": row["article_title"],
            "article_published_at_utc": row["article_published_at_utc"],
            "candidate_type_from_index": row["candidate_type_from_index"],
            "pairs": [{
                "candidate_mexc_symbol": symbol,
                "pair_as_published": symbol.replace("_", ""),
                "base_asset": symbol.split("_")[0],
                "quote_asset": symbol.split("_")[1],
                "pair_extraction_source": "EXPLICIT_PAIR_IN_TITLE",
            }],
        }

    def test_listing_and_delisting_form_a_bounded_interval(self):
        events = [
            self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z"),
            self.event("ABC_USDT", "DELISTING", "2026-11-07T06:00:00Z"),
        ]
        reconciled, intervals, coverage = reconcile_events(events, {})
        self.assertEqual(len(reconciled), 2)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0]["interval_status"], "BOUNDED_BY_ANNOUNCEMENT_EVENTS")
        self.assertEqual(intervals[0]["interval_start_utc"], "2026-11-01T12:00:00Z")
        self.assertEqual(intervals[0]["interval_end_utc"], "2026-11-07T06:00:00Z")
        self.assertFalse(intervals[0]["left_censored"])
        self.assertFalse(intervals[0]["right_censored"])
        self.assertEqual(coverage[0]["sequence_status"], "CONSISTENT_WITHIN_OBSERVED_EVENTS")

    def test_delisting_without_observed_listing_is_left_censored(self):
        events = [self.event("ABC_USDT", "DELISTING", "2026-11-07T06:00:00Z")]
        _, intervals, coverage = reconcile_events(events, {})
        self.assertEqual(intervals[0]["interval_status"], "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING")
        self.assertIsNone(intervals[0]["interval_start_utc"])
        self.assertEqual(intervals[0]["interval_end_utc"], "2026-11-07T06:00:00Z")
        self.assertTrue(intervals[0]["left_censored"])
        self.assertEqual(coverage[0]["sequence_status"], "LEFT_CENSORED")
        self.assertEqual(coverage[0]["sequence_issues"], "")
        self.assertIn("LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING", coverage[0]["sequence_notes"])

    def test_listing_without_observed_delisting_is_right_censored(self):
        events = [self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z")]
        _, intervals, _ = reconcile_events(events, {})
        self.assertEqual(intervals[0]["interval_status"], "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET")
        self.assertIsNone(intervals[0]["interval_end_utc"])
        self.assertTrue(intervals[0]["right_censored"])

    def test_duplicate_same_type_and_time_events_are_deduplicated(self):
        first = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z", "https://www.mexc.com/a/1")
        second = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z", "https://www.mexc.com/a/2")
        reconciled, intervals, coverage = reconcile_events([first, second], {})
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(len(reconciled[0]["source_urls"]), 2)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(coverage[0]["distinct_events"], 1)

    def test_multiple_listings_without_intervening_delisting_are_ambiguous_not_contradictory(self):
        events = [
            self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z"),
            self.event("ABC_USDT", "LISTING", "2026-11-02T12:00:00Z"),
        ]
        _, intervals, coverage = reconcile_events(events, {})
        self.assertEqual(coverage[0]["sequence_status"], "AMBIGUOUS_EVENT_SEQUENCE")
        self.assertEqual(coverage[0]["sequence_issues"], "")
        self.assertIn("MULTIPLE_LISTINGS_WITHOUT_INTERVENING_DELISTING", coverage[0]["sequence_notes"])
        self.assertEqual(len(intervals), 1)
        self.assertTrue(intervals[0]["right_censored"])

    def test_relisting_after_observed_delisting_does_not_compare_original_opening_time(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "snap",
                "observed_at_utc": "2026-12-07T16:00:00Z",
                "future_type": 1,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2025-11-01T12:00:00Z",
            }]
        }
        events = [
            self.event("ABC_USDT", "DELISTING", "2026-11-15T07:00:00Z"),
            self.event("ABC_USDT", "LISTING", "2026-12-02T12:00:00Z"),
        ]
        reconciled, intervals, coverage = reconcile_events(events, observations)
        relisting = next(row for row in reconciled if row["event_type"] == "LISTING")
        self.assertTrue(relisting["is_relisting_after_observed_delisting"])
        self.assertEqual(relisting["opening_time_comparison"], "NOT_APPLICABLE_TO_RELISTING_ORIGINAL_OPENING_TIME")
        self.assertEqual(len(intervals), 2)
        self.assertEqual(intervals[0]["interval_status"], "LEFT_CENSORED_DELISTING_WITHOUT_OBSERVED_LISTING")
        self.assertEqual(intervals[1]["interval_status"], "RIGHT_CENSORED_NO_DELISTING_EVENT_IN_PROCESSED_SET")
        self.assertEqual(coverage[0]["sequence_status"], "CENSORED_BOTH_SIDES")

    def test_current_snapshot_confirms_perpetual_and_opening_time_match(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = pathlib.Path(temp_dir)
            self.write_snapshot(
                directory,
                "snapshot-1",
                "2026-12-07T16:00:00Z",
                [{
                    "symbol": "ABC_USDT",
                    "future_type": 1,
                    "future_type_label": "PERPETUAL",
                    "state": 0,
                    "state_label": "ENABLED",
                    "opening_time_utc": "2026-11-01T12:00:00Z",
                    "opening_time_ms": 1793534400000,
                }],
            )
            observations, _, _ = load_snapshots(directory)
        event = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "MATCHED_PERPETUAL_AFTER_LISTING_EVENT")
        self.assertEqual(reconciled[0]["snapshot_evidence_side"], "POST_EVENT_ONLY")
        self.assertEqual(reconciled[0]["opening_time_comparison"], "MATCH_WITHIN_60_SECONDS")
        self.assertEqual(reconciled[0]["latest_snapshot_state_label"], "ENABLED")

    def test_delisting_requires_a_pre_event_snapshot(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "after",
                "observed_at_utc": "2026-12-07T16:00:00Z",
                "future_type": 1,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2026-11-01T12:00:00Z",
            }]
        }
        event = self.event("ABC_USDT", "DELISTING", "2026-11-07T06:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "POST_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_DELISTING")
        self.assertEqual(reconciled[0]["snapshot_evidence_side"], "POST_EVENT")
        self.assertEqual(reconciled[0]["event_relevant_snapshot_count"], 0)

    def test_pre_event_perpetual_snapshot_corroborates_delisting(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "before",
                "observed_at_utc": "2026-11-06T16:00:00Z",
                "future_type": 1,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2026-11-01T12:00:00Z",
            }]
        }
        event = self.event("ABC_USDT", "DELISTING", "2026-11-07T06:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "MATCHED_PERPETUAL_BEFORE_DELISTING_EVENT")
        self.assertEqual(reconciled[0]["snapshot_evidence_side"], "PRE_EVENT")

    def test_pre_event_snapshot_does_not_confirm_a_later_listing(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "before",
                "observed_at_utc": "2026-10-30T16:00:00Z",
                "future_type": 1,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2026-10-01T12:00:00Z",
            }]
        }
        event = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "PRE_EVENT_SNAPSHOT_ONLY_NOT_CONFIRMING_LISTING")
        self.assertEqual(reconciled[0]["snapshot_evidence_side"], "PRE_EVENT_ONLY")

    def test_opening_time_disagreement_is_reported_not_rewritten(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "snap",
                "observed_at_utc": "2026-12-07T16:00:00Z",
                "future_type": 1,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2026-11-02T12:00:00Z",
            }]
        }
        event = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["opening_time_comparison"], "DISAGREEMENT_OVER_1_HOUR")
        self.assertEqual(reconciled[0]["event_time_utc"], "2026-11-01T12:00:00Z")

    def test_no_snapshot_match_does_not_infer_contract_never_existed(self):
        event = self.event("DELISTED_USDT", "DELISTING", "2026-11-07T06:00:00Z")
        reconciled, _, _ = reconcile_events([event], {})
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "NO_MATCH_IN_RETAINED_SNAPSHOTS")
        self.assertEqual(reconciled[0]["historical_eligibility_status"], "EVENT_EVIDENCE_ONLY; COMPLETE_HISTORY_NOT_ESTABLISHED")

    def test_non_perpetual_snapshot_match_is_a_product_type_conflict(self):
        observations = {
            "ABC_USDT": [{
                "snapshot_id": "snap",
                "observed_at_utc": "2026-12-07T16:00:00Z",
                "future_type": 2,
                "state": 0,
                "state_label": "ENABLED",
                "opening_time_utc": "2026-11-01T12:00:00Z",
            }]
        }
        event = self.event("ABC_USDT", "LISTING", "2026-11-01T12:00:00Z")
        reconciled, _, _ = reconcile_events([event], observations)
        self.assertEqual(reconciled[0]["snapshot_reconciliation"], "PRODUCT_TYPE_CONFLICT_AFTER_LISTING_EVENT")

    def test_loads_article_events_and_keeps_stock_excluded_in_review_queue(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = pathlib.Path(temp_dir) / "parsed_events.jsonl.gz"
            self.write_events(path, [
                self.article("LISTING", "2026-11-01T12:00:00Z", "ABC_USDT"),
                {
                    "review_status": "EXCLUDED_STOCK_FUTURES",
                    "article_url": "https://www.mexc.com/stock",
                    "article_title_from_index": "Stock Futures",
                    "review_reasons": ["STOCK_FUTURES_EXCLUDED"],
                },
            ])
            events, unresolved = load_confirmed_pair_events(path)
        self.assertEqual(len(events), 1)
        self.assertEqual(len(unresolved), 1)
        self.assertEqual(unresolved[0]["review_status"], "EXCLUDED_STOCK_FUTURES")

    def test_full_reconciliation_writes_manifest_and_coverage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            snapshots = root / "snapshots"
            self.write_snapshot(snapshots, "snapshot-1", "2026-12-07T16:00:00Z", [])
            events_path = root / "events.jsonl.gz"
            self.write_events(events_path, [self.article("DELISTING", "2026-11-07T06:00:00Z", "ABC_USDT")])
            output = root / "output"
            args = type("Args", (), {
                "events": str(events_path),
                "snapshots_dir": str(snapshots),
                "output_dir": str(output),
            })()
            result = run_reconcile(args)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            with gzip.open(output / "eligibility_intervals.jsonl.gz", "rt", encoding="utf-8") as stream:
                intervals = [json.loads(line) for line in stream if line.strip()]
        self.assertEqual(result, 0)
        self.assertEqual(manifest["historical_universe_acceptance"], "NOT_ESTABLISHED")
        self.assertEqual(manifest["deduplicated_pair_events"], 1)
        self.assertEqual(len(intervals), 1)
        self.assertTrue(intervals[0]["left_censored"])


if __name__ == "__main__":
    unittest.main()
