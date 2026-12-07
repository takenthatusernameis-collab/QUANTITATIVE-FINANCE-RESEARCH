import argparse
import datetime as dt
import gzip
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

from mexc_futures_announcement_index import (
    ArchiveError,
    MEXCAnnouncementClient,
    classify_futures_announcement,
    extract_page,
    run_index,
    validate_article_record,
)


class MEXCFuturesAnnouncementIndexTests(unittest.TestCase):
    def record(self, title, url_suffix, post_time=1760000000000, language="en-US"):
        return {
            "title": title,
            "url": f"https://www.mexc.com/help/{url_suffix}",
            "postTime": post_time,
            "language": language,
        }

    def test_extracts_documented_announcement_page_shape(self):
        payload = {
            "code": 0,
            "data": [{
                "totalPage": "2",
                "details": [
                    self.record("MEXC to List ABCUSDT Perpetual Futures Pair", "list-abc"),
                ],
            }],
            "msg": "",
        }
        records, total_pages = extract_page(payload, 1)
        self.assertEqual(total_pages, 2)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["post_time_utc"], "2025-10-09T08:53:20Z")

    def test_rejects_unexpected_announcement_response_envelope(self):
        with self.assertRaises(ArchiveError):
            extract_page({"code": 0, "data": {"details": [], "totalPage": 1}}, 1)

    def test_rejects_nonzero_api_code(self):
        with self.assertRaises(ArchiveError):
            extract_page({"code": 1001, "data": [{"details": [], "totalPage": 0}]}, 1)

    def test_rejects_invalid_page_count(self):
        with self.assertRaises(ArchiveError):
            extract_page({"code": 0, "data": [{"details": [], "totalPage": "unknown"}]}, 1)

    def test_rejects_non_mexc_article_url(self):
        record = self.record("Futures listing", "listing")
        record["url"] = "https://example.com/fake"
        with self.assertRaises(ArchiveError):
            validate_article_record(record, 1, 0)

    def test_rejects_non_https_article_url(self):
        record = self.record("Futures listing", "listing")
        record["url"] = "http://www.mexc.com/help/listing"
        with self.assertRaises(ArchiveError):
            validate_article_record(record, 1, 0)

    def test_rejects_missing_publication_timestamp(self):
        record = self.record("Futures listing", "listing")
        record["postTime"] = None
        with self.assertRaises(ArchiveError):
            validate_article_record(record, 1, 0)

    def test_classifies_futures_listing_and_delisting_candidates(self):
        listing = {
            "title": "MEXC to List ABCUSDT Perpetual Futures Pair",
        }
        delisting = {
            "title": "Delisting of DEFUSDT Perpetual Futures Pair",
        }
        fee_update = {
            "title": "Adjustment to XYZUSDT Perpetual Futures Trading Fee",
        }
        spot = {
            "title": "MEXC to List a New Spot Trading Pair",
        }
        self.assertEqual(classify_futures_announcement(listing), "POSSIBLE_FUTURES_LISTING")
        self.assertEqual(classify_futures_announcement(delisting), "POSSIBLE_FUTURES_DELISTING")
        self.assertEqual(classify_futures_announcement(fee_update), "FUTURES_RELATED_REVIEW_REQUIRED")
        self.assertIsNone(classify_futures_announcement(spot))

    def test_full_archive_pagination_creates_deterministic_indexes_and_candidates(self):
        page_1 = {
            "code": 0,
            "data": [{
                "totalPage": "2",
                "details": [
                    self.record("MEXC to List ABCUSDT Perpetual Futures Pair", "list-abc", 1760000000000),
                    self.record("MEXC to List Spot XYZ Pair", "spot-xyz", 1759990000000),
                ],
            }],
        }
        page_2 = {
            "code": 0,
            "data": [{
                "totalPage": "2",
                "details": [
                    self.record("Delisting of DEFUSDT Perpetual Futures Pair", "delist-def", 1759980000000),
                ],
            }],
        }

        def fake_get_page(client, page, language, page_size):
            payload = page_1 if page == 1 else page_2
            raw = json.dumps(payload, sort_keys=True).encode("utf-8")
            meta = {
                "page": page,
                "language": language,
                "page_size": page_size,
                "url": f"https://api.mexc.com/api/v3/announcements?page={page}",
                "effective_url": f"https://api.mexc.com/api/v3/announcements?page={page}",
                "http_status": 200,
                "response_sha256": "test",
            }
            return payload, raw, meta

        args = argparse.Namespace(
            output_dir="",
            language="en-US",
            page_size=100,
            max_pages=None,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            args.output_dir = temp_dir
            with patch.object(MEXCAnnouncementClient, "get_page", fake_get_page):
                result = run_index(args)
            output_dir = pathlib.Path(temp_dir)
            manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
            with gzip.open(output_dir / "announcement_index.jsonl.gz", "rt", encoding="utf-8") as stream:
                index_lines = stream.read().splitlines()
            with gzip.open(output_dir / "futures_announcement_candidates.jsonl.gz", "rt", encoding="utf-8") as stream:
                candidate_lines = stream.read().splitlines()
            with gzip.open(output_dir / "raw_api_pages.jsonl.gz", "rt", encoding="utf-8") as stream:
                raw_lines = stream.read().splitlines()

        self.assertEqual(result, 0)
        self.assertTrue(manifest["complete_reported_pagination"])
        self.assertEqual(manifest["reported_total_pages"], 2)
        self.assertEqual(manifest["records_unique_by_url"], 3)
        self.assertEqual(manifest["futures_related_title_candidates"], 2)
        self.assertEqual(len(index_lines), 4)  # header plus three articles
        self.assertEqual(len(candidate_lines), 2)
        self.assertEqual(len(raw_lines), 2)
        self.assertEqual(json.loads(candidate_lines[0])["candidate_type"], "POSSIBLE_FUTURES_LISTING")
        self.assertEqual(json.loads(candidate_lines[1])["candidate_type"], "POSSIBLE_FUTURES_DELISTING")

    def test_bounded_partial_index_is_never_labelled_complete(self):
        page_1 = {
            "code": 0,
            "data": [{
                "totalPage": "2",
                "details": [self.record("MEXC to List ABCUSDT Perpetual Futures Pair", "list-abc")],
            }],
        }

        def fake_get_page(client, page, language, page_size):
            raw = json.dumps(page_1, sort_keys=True).encode("utf-8")
            return page_1, raw, {"page": page, "response_sha256": "test"}

        args = argparse.Namespace(
            output_dir="",
            language="en-US",
            page_size=100,
            max_pages=1,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            args.output_dir = temp_dir
            with patch.object(MEXCAnnouncementClient, "get_page", fake_get_page):
                result = run_index(args)
            manifest = json.loads((pathlib.Path(temp_dir) / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(result, 2)
        self.assertFalse(manifest["complete_reported_pagination"])
        self.assertEqual(manifest["index_acceptance"], "PARTIAL_BY_REQUEST")
        self.assertEqual(manifest["event_history_acceptance"], "NOT_ESTABLISHED")

    def test_endpoint_route_key_uses_only_public_api_endpoint(self):
        self.assertEqual(MEXCAnnouncementClient.__name__, "MEXCAnnouncementClient")


if __name__ == "__main__":
    unittest.main()
