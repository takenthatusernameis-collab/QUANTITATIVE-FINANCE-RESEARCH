import csv
import datetime as dt
import gzip
import io
import json
import pathlib
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from mexc_point_in_time_acquisition import (
    AcquisitionError,
    KLINE_CHUNK_DAYS,
    KLINE_COLUMNS,
    MIN_REQUEST_INTERVAL_SECONDS,
    MEXCClient,
    acquisition_for_symbol,
    day_floor,
    extract_catalogue,
    funding_reconciliation_summary,
    main,
    opening_time_info,
    parse_utc,
    request_json_with_provenance,
    retry_after_seconds,
    retry_backoff_seconds,
    reuse_prior_source,
    load_resume_state,
    run_historical,
    symbol_filename,
    validate_funding_page,
    validate_kline_payload,
    write_gzip_csv,
    write_json,
    write_snapshot_jsonl,
)


class MEXCPointInTimeAcquisitionTests(unittest.TestCase):
    def test_request_provenance_logs_failed_then_successful_retry_once(self):
        class FakeClient:
            def __init__(self):
                self.request_log = []

            def get_json(self, path, params):
                failed = {
                    "event": "request_attempt", "outcome": "FAILED",
                    "http_status": 500, "attempt": 1, "url": "https://api.mexc.com" + path,
                }
                succeeded = {
                    "event": "request_attempt", "outcome": "SUCCESS",
                    "http_status": 200, "attempt": 2, "url": "https://api.mexc.com" + path,
                }
                self.request_log.extend([failed, succeeded])
                payload = {"success": True, "code": 0, "data": {"ok": True}}
                raw = json.dumps(payload, sort_keys=True).encode()
                return payload, raw, succeeded

        client = FakeClient()
        provenance = io.StringIO()
        payload, raw, returned_meta = request_json_with_provenance(
            client, "/api/v1/contract/funding_rate/history",
            {"symbol": "A_USDT"}, provenance,
            {"symbol": "A_USDT", "data_type": "funding", "page": 1},
        )
        events = [json.loads(line) for line in provenance.getvalue().splitlines()]
        self.assertTrue(payload["success"])
        self.assertTrue(raw)
        self.assertEqual(returned_meta["symbol"], "A_USDT")
        self.assertEqual([event["outcome"] for event in events], ["FAILED", "SUCCESS"])
        self.assertEqual([event["attempt"] for event in events], [1, 2])
        self.assertEqual([event["symbol"] for event in events], ["A_USDT", "A_USDT"])
        self.assertEqual(sum(event["attempt"] == 2 for event in events), 1)

    def test_recovery_workflow_persist_step_accepts_its_consumed_marker(self):
        workflow_path = pathlib.Path(".github/workflows/mexc-historical-data-recovery.yml")
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertIn('MARKER="data/mexc/recovery_dispatches/47891620454.json"', workflow)
        self.assertIn("verify_consumed_marker", workflow)
        self.assertIn('marker.get("recovery_run_id") == run_id', workflow)
        persist = workflow.split("- name: Persist compact recovery evidence on main", 1)[1]
        persist = persist.split("\n      - name:", 1)[0]
        self.assertIn('git show "origin/main:$MARKER"', persist)
        self.assertNotIn("refusing duplicate acquisition", persist)
        self.assertIn("idempotently complete", persist)

    def test_request_provenance_success_falls_back_when_client_has_no_log(self):
        class FakeClient:
            def get_json(self, path, params):
                payload = {"success": True, "code": 0, "data": []}
                raw = json.dumps(payload).encode()
                meta = {"event": "request_attempt", "outcome": "SUCCESS", "attempt": 1}
                return payload, raw, meta

        provenance = io.StringIO()
        request_json_with_provenance(
            FakeClient(), "/api/v1/contract/detail", {}, provenance,
            {"source": "catalogue"},
        )
        events = [json.loads(line) for line in provenance.getvalue().splitlines()]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event"], "request_attempt")
        self.assertEqual(events[0]["source"], "catalogue")

    def test_funding_reconciliation_verifies_persisted_file_and_is_independent_of_candles(self):
        import hashlib

        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            funding_path = root / "funding" / "A_USDT.csv.gz"
            expected_time = 86400000
            write_gzip_csv(funding_path, [
                "symbol", "settle_time_ms", "settle_time_utc", "funding_rate"
            ], [{
                "symbol": "A_USDT",
                "settle_time_ms": expected_time,
                "settle_time_utc": "1970-01-02T00:00:00Z",
                "funding_rate": 0.0001,
            }])
            coverage = [{
                "symbol": "A_USDT",
                "candle_source_status": "FAILED",
                "funding_source_status": "COMPLETED",
                "funding_file": "funding/A_USDT.csv.gz",
                "funding_file_sha256": hashlib.sha256(funding_path.read_bytes()).hexdigest(),
                "funding_rows": 1,
                "funding_total_count_reported": 1,
                "funding_total_pages_reported": 1,
                "funding_duplicate_rows": 0,
                "funding_count_reconciliation": "PASS",
                "funding_first_settle_utc": "1970-01-02T00:00:00Z",
                "funding_last_settle_utc": "1970-01-02T00:00:00Z",
            }]
            valid = funding_reconciliation_summary(coverage, output_dir=root)
            self.assertTrue(valid["funding_history_all_pages_reconciled"])
            self.assertEqual(valid["funding_artifact_files_verified"], 1)

            funding_path.write_bytes(funding_path.read_bytes() + b"tamper")
            invalid = funding_reconciliation_summary(coverage, output_dir=root)
            self.assertFalse(invalid["funding_history_all_pages_reconciled"])
            self.assertIn("A_USDT", invalid["funding_reconciliation_failure_symbols"])
            self.assertTrue(any(
                reason.startswith("ARTIFACT_VALIDATION_FAILED")
                for reason in invalid["funding_reconciliation_failure_reasons"]["A_USDT"]
            ))

    def test_funding_page_reconciliation_is_independent_of_candle_failures(self):
        coverage = [
            {
                "symbol": "A_USDT",
                "candle_source_status": "FAILED",
                "funding_source_status": "COMPLETED",
                "funding_file": "funding/A_USDT.csv.gz",
                "funding_count_reconciliation": "PASS",
            },
            {
                "symbol": "B_USDT",
                "candle_source_status": "COMPLETED",
                "funding_source_status": "REUSED_VALIDATED",
                "funding_file": "funding/B_USDT.csv.gz",
                "funding_count_reconciliation": "PASS",
            },
        ]
        summary = funding_reconciliation_summary(coverage)
        self.assertTrue(summary["funding_history_all_pages_reconciled"])
        self.assertEqual(summary["funding_symbols_with_all_pages_reconciled"], 2)
        self.assertEqual(summary["funding_reconciliation_failure_symbols"], [])

        coverage[1]["funding_count_reconciliation"] = "MISMATCH"
        summary = funding_reconciliation_summary(coverage)
        self.assertFalse(summary["funding_history_all_pages_reconciled"])
        self.assertEqual(summary["funding_reconciliation_failure_symbols"], ["B_USDT"])

    def contract(self, symbol, future_type=1, state=0, **extra):
        return {
            "symbol": symbol,
            "baseCoin": symbol.split("_")[0],
            "quoteCoin": "USDT",
            "settleCoin": "USDT",
            "futureType": future_type,
            "state": state,
            **extra,
        }

    def test_extracts_all_perpetual_states_without_active_only_filter(self):
        rows = [
            self.contract("A_USDT", future_type=1, state=0),
            self.contract("B_USDT", future_type=1, state=2),
            self.contract("C_USDT", future_type=2, state=0),
        ]
        instruments, summary = extract_catalogue({"success": True, "code": 0, "data": rows})
        perpetuals = [row for row in instruments if row["future_type"] == 1]
        self.assertEqual([row["symbol"] for row in perpetuals], ["A_USDT", "B_USDT"])
        self.assertEqual(summary["perpetual_records"], 2)
        self.assertEqual(summary["state_counts"]["COMPLETED"], 1)

    def test_all_perpetuals_remain_research_members_regardless_of_margin_or_api_flags(self):
        rows = [
            self.contract("ISOLATED_USDT", positionOpenType=1, apiAllowed=True),
            self.contract("CROSS_USDT", positionOpenType=2, apiAllowed=False),
            self.contract("BOTH_USDT", positionOpenType=3, apiAllowed=True),
            self.contract("CLOSED_USDT", state=2, positionOpenType=1, apiAllowed=False),
            self.contract("DAILY_USDT", future_type=2, positionOpenType=3, apiAllowed=True),
        ]
        instruments, summary = extract_catalogue({"success": True, "code": 0, "data": rows})
        perpetuals = [row for row in instruments if row["future_type"] == 1]
        self.assertEqual([row["symbol"] for row in perpetuals], [
            "ISOLATED_USDT", "CROSS_USDT", "BOTH_USDT", "CLOSED_USDT"
        ])
        self.assertEqual(summary["perpetual_records"], 4)
        self.assertEqual(summary["active_perpetual_research_candidates"], 3)
        self.assertEqual(summary["perpetual_position_open_type_counts"], {
            "ISOLATED_ONLY": 2, "CROSS_ONLY": 1, "CROSS_AND_ISOLATED": 1
        })
        self.assertEqual(summary["perpetual_api_allowed_counts"], {
            "true": 2, "false": 2, "unknown": 0
        })
        self.assertEqual(perpetuals[0]["position_open_type_label"], "ISOLATED_ONLY")
        self.assertEqual(perpetuals[1]["api_allowed"], False)
        self.assertEqual(perpetuals[3]["state"], 2)

    def test_preserves_api_allowed_false_hidden_and_zero_volume_flags(self):
        rows = [
            self.contract("A_USDT", apiAllowed=False, isHidden=True, vol24=0),
        ]
        instruments, _ = extract_catalogue({"success": True, "code": 0, "data": rows})
        self.assertEqual(instruments[0]["api_allowed"], False)
        self.assertTrue(instruments[0]["is_hidden"])

    def test_snapshot_jsonl_writes_header_then_sorted_instrument_rows(self):
        snapshot = {
            "snapshot_id": "20261207T000000Z",
            "observed_at_utc": "2026-12-07T00:00:00Z",
            "instruments": [
                {"symbol": "Z_USDT", "future_type": 1, "raw_fields": {"symbol": "Z_USDT", "maxLeverage": 10}},
                {"symbol": "A_USDT", "future_type": 1, "raw_fields": {"symbol": "A_USDT", "maxLeverage": 20}},
            ],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = pathlib.Path(temp_dir) / "snapshot.jsonl.gz"
            repeat_path = pathlib.Path(temp_dir) / "snapshot-repeat.jsonl.gz"
            write_snapshot_jsonl(path, snapshot)
            write_snapshot_jsonl(repeat_path, snapshot)
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                lines = stream.read().splitlines()
            self.assertEqual(path.read_bytes(), repeat_path.read_bytes())
        self.assertEqual(len(lines), 3)
        header = json.loads(lines[0])
        first = json.loads(lines[1])
        second = json.loads(lines[2])
        self.assertEqual(header["record_type"], "snapshot_header")
        self.assertEqual(first["record_type"], "instrument")
        self.assertEqual([first["symbol"], second["symbol"]], ["A_USDT", "Z_USDT"])
        self.assertEqual(first["raw_fields"], {"symbol": "A_USDT", "maxLeverage": 20})

    def test_missing_future_type_is_reported_not_guessed(self):
        row = self.contract("A_USDT")
        del row["futureType"]
        instruments, summary = extract_catalogue({"success": True, "code": 0, "data": [row]})
        self.assertIsNone(instruments[0]["future_type"])
        self.assertEqual(summary["future_type_unknown_records"], 1)
        self.assertEqual(summary["perpetual_records"], 0)

    def test_duplicate_symbols_are_rejected(self):
        rows = [self.contract("A_USDT"), self.contract("A_USDT")]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": rows})

    def test_unknown_contract_state_is_rejected(self):
        rows = [self.contract("A_USDT", state=9)]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": rows})

    def test_required_contract_identity_fields_are_rejected_when_missing(self):
        row = self.contract("A_USDT")
        del row["settleCoin"]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": [row]})

    def test_opening_time_is_interpreted_as_milliseconds(self):
        row = {"openingTime": 1760440200000}
        millis, timestamp = opening_time_info(row)
        self.assertEqual(millis, 1760440200000)
        self.assertEqual(timestamp, "2025-10-14T11:10:00Z")

    def test_missing_or_invalid_opening_time_is_unknown(self):
        self.assertEqual(opening_time_info({}), (None, None))
        self.assertEqual(opening_time_info({"openingTime": "not-a-time"}), (None, None))

    def test_parse_utc_requires_explicit_utc_offset(self):
        self.assertEqual(parse_utc("2026-12-01T00:00:00Z"), dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T00:00:00")
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T00:00:00+02:00")

    def test_daily_boundaries_require_midnight(self):
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T01:00:00Z", midnight_required=True)

    def test_day_floor_is_utc_and_removes_time(self):
        value = dt.datetime(2026, 12, 1, 23, 59, tzinfo=dt.timezone.utc)
        self.assertEqual(day_floor(value), dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))

    def valid_kline(self):
        return {
            "success": True,
            "code": 0,
            "data": {
                "time": [86400, 172800],
                "open": [10, 11],
                "high": [12, 13],
                "low": [9, 10],
                "close": [11, 12],
                "vol": [100, 120],
                "amount": [1000, 1400],
            },
        }

    def test_validates_daily_ohlcv_and_amount(self):
        rows = validate_kline_payload(self.valid_kline(), "A_USDT", 86400, 259200)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["time"], 172800)
        self.assertEqual(rows[0]["amount"], 1000)

    def test_rejects_misaligned_kline_arrays(self):
        payload = self.valid_kline()
        payload["data"]["close"] = [11]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_non_utc_midnight_daily_timestamp(self):
        payload = self.valid_kline()
        payload["data"]["time"] = [86401, 172801]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_conflicting_ohlc_values(self):
        payload = self.valid_kline()
        payload["data"]["high"] = [10.5, 13]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_non_monotonic_or_duplicate_candle_times(self):
        payload = self.valid_kline()
        payload["data"]["time"] = [172800, 86400]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_validates_funding_page_using_documented_fields(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000,
                "totalCount": 2,
                "totalPage": 1,
                "currentPage": 1,
                "resultList": [
                    {"symbol": "A_USDT", "fundingRate": 0.0001, "settleTime": 1000},
                    {"symbol": "A_USDT", "fundingRate": -0.0001, "settleTime": 2000},
                ],
            },
        }
        meta, rows = validate_funding_page(payload, "A_USDT", 1)
        self.assertEqual(meta["total_count"], 2)
        self.assertEqual(len(rows), 2)

    def test_rejects_funding_page_with_wrong_symbol(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 1, "totalPage": 1, "currentPage": 1,
                "resultList": [{"symbol": "B_USDT", "fundingRate": 0.1, "settleTime": 1000}],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_rejects_unexpected_funding_page_number(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 0, "totalPage": 0, "currentPage": 2,
                "resultList": [],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_rejects_excessive_funding_pagination(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 999999, "totalPage": 501, "currentPage": 1,
                "resultList": [],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_endpoint_route_keys_are_stable_across_symbols(self):
        self.assertEqual(
            MEXCClient.route_key("/api/v1/contract/kline/A_USDT"),
            MEXCClient.route_key("/api/v1/contract/kline/B_USDT"),
        )
        self.assertEqual(
            MEXCClient.route_key("/api/v1/contract/funding_rate/history"),
            "/api/v1/contract/funding_rate/history",
        )

    def test_early_failure_still_persists_a_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = main([
                "historical",
                "--start-utc", "not-a-valid-date",
                "--output-dir", temp_dir,
            ])
            manifest = json.loads((pathlib.Path(temp_dir) / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(result, 1)
        self.assertEqual(manifest["execution_status"], "FAILED_BEFORE_COMPLETION")
        self.assertEqual(manifest["source_acceptance"], "NOT_ESTABLISHED")
        self.assertEqual(manifest["error_class"], "AcquisitionError")

    def test_full_symbol_acquisition_chunks_candles_and_pages_funding(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def get_json(self, path, params=None):
                params = params or {}
                self.calls.append((path, dict(params)))
                if path.startswith("/api/v1/contract/kline/"):
                    timestamp = int(params["start"])
                    payload = {
                        "success": True,
                        "code": 0,
                        "data": {
                            "time": [timestamp],
                            "open": [10],
                            "high": [12],
                            "low": [9],
                            "close": [11],
                            "vol": [5],
                            "amount": [50],
                        },
                    }
                elif path == "/api/v1/contract/funding_rate/history":
                    page = int(params["page_num"])
                    start_row = 0 if page == 1 else 1000
                    end_row = 1000 if page == 1 else 1001
                    payload = {
                        "success": True,
                        "code": 0,
                        "data": {
                            "pageSize": 1000,
                            "totalCount": 1001,
                            "totalPage": 2,
                            "currentPage": page,
                            "resultList": [
                                {
                                    "symbol": "A_USDT",
                                    "fundingRate": 0.0001,
                                    "settleTime": 1000 + index,
                                }
                                for index in range(start_row, end_row)
                            ],
                        },
                    }
                else:
                    raise AssertionError(f"unexpected endpoint {path}")
                raw = json.dumps(payload, sort_keys=True).encode("utf-8")
                meta = {
                    "url": "https://api.mexc.com" + path,
                    "effective_url": "https://api.mexc.com" + path,
                    "http_status": 200,
                    "response_sha256": "test-sha256",
                    "response_bytes": len(raw),
                }
                return payload, raw, meta

        instruments, _ = extract_catalogue({
            "success": True,
            "code": 0,
            "data": [self.contract("A_USDT", future_type=1, state=2)],
        })
        client = FakeClient()
        end_epoch = (KLINE_CHUNK_DAYS * 2 + 2) * 86400
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = pathlib.Path(temp_dir)
            provenance = io.StringIO()
            coverage = acquisition_for_symbol(
                client, instruments[0], 0, end_epoch, output_dir, provenance
            )
            with gzip.open(output_dir / coverage["candle_file"], "rt", encoding="utf-8") as stream:
                candle_rows = list(csv.DictReader(stream))
            with gzip.open(output_dir / coverage["funding_file"], "rt", encoding="utf-8") as stream:
                funding_rows = list(csv.DictReader(stream))

        kline_calls = [call for call in client.calls if call[0].startswith("/api/v1/contract/kline/")]
        funding_calls = [call for call in client.calls if call[0] == "/api/v1/contract/funding_rate/history"]
        self.assertEqual(len(kline_calls), 3)
        self.assertEqual(len(funding_calls), 2)
        self.assertEqual(coverage["candle_requests"], 3)
        self.assertEqual(coverage["candle_rows"], 3)
        self.assertEqual(coverage["candle_missing_internal_days"], (KLINE_CHUNK_DAYS * 2 + 1) - 3)
        self.assertEqual(coverage["candle_unobserved_trailing_days_after_last_bar"], 1)
        self.assertEqual(coverage["candle_coverage_status"], "INTERNAL_GAPS_DETECTED")
        self.assertEqual(coverage["funding_requests"], 2)
        self.assertEqual(coverage["funding_total_pages_reported"], 2)
        self.assertEqual(coverage["funding_rows"], 1001)
        self.assertEqual(len(candle_rows), 3)
        self.assertEqual(len(funding_rows), 1001)
        self.assertEqual(coverage["state_label_at_catalogue_snapshot"], "COMPLETED")
        self.assertEqual(len(provenance.getvalue().splitlines()), 5)


    def test_bad_candle_payload_does_not_prevent_valid_funding_retrieval(self):
        class FakeClient:
            def __init__(self):
                self.request_log = []

            def get_json(self, path, params=None):
                params = params or {}
                if path.startswith("/api/v1/contract/kline/"):
                    payload = {
                        "success": True, "code": 0,
                        "data": {
                            "time": [86400], "open": [10], "high": [9], "low": [8],
                            "close": [9], "vol": [5], "amount": [45],
                        },
                    }
                elif path == "/api/v1/contract/funding_rate/history":
                    payload = {
                        "success": True, "code": 0,
                        "data": {"pageSize": 1000, "totalCount": 0, "totalPage": 0,
                                 "currentPage": 1, "resultList": []},
                    }
                else:
                    raise AssertionError(path)
                raw = json.dumps(payload, sort_keys=True).encode()
                meta = {
                    "event": "request_attempt", "outcome": "SUCCESS",
                    "url": "https://api.mexc.com" + path, "http_status": 200,
                    "response_sha256": "test", "response_bytes": len(raw), "attempt": 1,
                }
                self.request_log.append(meta)
                return payload, raw, meta

        instrument = {
            "symbol": "A_USDT", "future_type": 1, "state": 0, "state_label": "ENABLED",
            "opening_time_ms": None, "opening_time_utc": None,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir)
            provenance = io.StringIO()
            coverage = acquisition_for_symbol(
                FakeClient(), instrument, 86400, 172800, output, provenance
            )
            self.assertEqual(coverage["candle_source_status"], "FAILED")
            self.assertIn("all returned daily candle rows were quarantined", coverage["candle_error"])
            self.assertEqual(coverage["candle_validation_status"], "ALL_ROWS_QUARANTINED")
            self.assertEqual(coverage["candle_quarantined_rows"], 1)
            self.assertEqual(coverage["candle_coverage_status"], "ALL_ROWS_QUARANTINED")
            self.assertEqual(coverage["funding_source_status"], "COMPLETED")
            self.assertEqual(coverage["instrument_execution_status"], "PARTIAL_SOURCE_FAILURE")
            self.assertFalse(coverage["candle_file"])
            self.assertTrue((output / coverage["funding_file"]).is_file())
            quarantine_path = output / coverage["candle_quarantine_file"]
            self.assertTrue(quarantine_path.is_file())
            quarantined = [json.loads(line) for line in quarantine_path.read_text().splitlines()]
            self.assertEqual(len(quarantined), 1)
            self.assertEqual(quarantined[0]["reason"], "HIGH_BELOW_OPEN_CLOSE_OR_LOW")
            self.assertEqual(coverage["candle_quarantine_file_sha256"],
                             __import__("hashlib").sha256(quarantine_path.read_bytes()).hexdigest())
            captured = list((output / "raw" / "validation_failures").glob("*.bin"))
            self.assertEqual(len(captured), 1)
            events = [json.loads(line) for line in provenance.getvalue().splitlines()]
            quarantine_events = [
                event for event in events
                if event.get("event") == "validation_failure"
                and event.get("validation_severity") == "ROW_LEVEL_QUARANTINE"
            ]
            self.assertEqual(len(quarantine_events), 1)
            self.assertEqual(quarantine_events[0]["quarantined_row_count"], 1)
            self.assertEqual(len(quarantine_events[0]["raw_response_sha256"]), 64)

    def test_row_level_ohlcv_quarantine_preserves_valid_candles_and_funding(self):
        class FakeClient:
            def __init__(self):
                self.request_log = []

            def get_json(self, path, params=None):
                if path.startswith("/api/v1/contract/kline/"):
                    payload = {
                        "success": True, "code": 0,
                        "data": {
                            "time": [86400, 172800, 259200],
                            "open": [10, 11, 12],
                            "high": [12, 10, 14],
                            "low": [9, 10, 11],
                            "close": [11, 12, 13],
                            "vol": [5, 6, 7],
                            "amount": [55, 66, 91],
                        },
                    }
                elif path == "/api/v1/contract/funding_rate/history":
                    payload = {
                        "success": True, "code": 0,
                        "data": {"pageSize": 1000, "totalCount": 0, "totalPage": 0,
                                 "currentPage": 1, "resultList": []},
                    }
                else:
                    raise AssertionError(path)
                raw = json.dumps(payload, sort_keys=True).encode()
                meta = {
                    "event": "request_attempt", "outcome": "SUCCESS",
                    "url": "https://api.mexc.com" + path, "http_status": 200,
                    "response_sha256": __import__("hashlib").sha256(raw).hexdigest(),
                    "response_bytes": len(raw), "attempt": 1,
                }
                self.request_log.append(meta)
                return payload, raw, meta

        instrument = {
            "symbol": "A_USDT", "future_type": 1, "state": 0, "state_label": "ENABLED",
            "opening_time_ms": None, "opening_time_utc": None,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir)
            provenance = io.StringIO()
            coverage = acquisition_for_symbol(
                FakeClient(), instrument, 86400, 345600, output, provenance
            )
            with gzip.open(output / coverage["candle_file"], "rt", encoding="utf-8") as stream:
                candle_rows = list(csv.DictReader(stream))
            quarantine_path = output / coverage["candle_quarantine_file"]
            quarantine = [json.loads(line) for line in quarantine_path.read_text().splitlines()]
            events = [json.loads(line) for line in provenance.getvalue().splitlines()]

        self.assertEqual(coverage["candle_source_status"], "COMPLETED")
        self.assertEqual(coverage["candle_validation_status"], "PARTIAL_ROW_QUARANTINE")
        self.assertEqual(coverage["candle_rows"], 2)
        self.assertEqual(coverage["candle_quarantined_rows"], 1)
        self.assertEqual([int(row["time"]) for row in candle_rows], [86400, 259200])
        self.assertEqual(quarantine[0]["time"], 172800)
        self.assertEqual(quarantine[0]["raw_ohlcv"]["high"], 10)
        self.assertEqual(coverage["funding_source_status"], "COMPLETED")
        self.assertEqual(coverage["instrument_execution_status"], "COMPLETED")
        self.assertTrue(any(
            event.get("event") == "validation_failure"
            and event.get("validation_severity") == "ROW_LEVEL_QUARANTINE"
            for event in events
        ))

    def test_mexc_client_serializes_concurrent_request_starts(self):
        import threading

        clock = [100.0]
        clock_lock = threading.Lock()
        sleep_calls = []
        calls = []

        def fake_monotonic():
            with clock_lock:
                return clock[0]

        def fake_sleep(seconds):
            with clock_lock:
                sleep_calls.append(seconds)
                clock[0] += seconds

        class FakeResponse(io.BytesIO):
            status = 200
            headers = {"Content-Type": "application/json"}

            def __init__(self, body, url):
                super().__init__(body)
                self.url = url

            def geturl(self):
                return self.url

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                self.close()

        response_body = json.dumps({"success": True, "code": 0, "data": {}}).encode()

        def fake_urlopen(request, timeout):
            with clock_lock:
                calls.append(request.full_url)
            return FakeResponse(response_body, request.full_url)

        client = MEXCClient()
        self.assertEqual(MIN_REQUEST_INTERVAL_SECONDS, 1.5)
        threads = [
            threading.Thread(
                target=client.get_json,
                args=("/api/v1/contract/funding_rate/history", {"symbol": symbol}),
            )
            for symbol in ("A_USDT", "B_USDT")
        ]
        with patch("mexc_point_in_time_acquisition.time.monotonic", side_effect=fake_monotonic), \
             patch("mexc_point_in_time_acquisition.time.sleep", side_effect=fake_sleep), \
             patch("mexc_point_in_time_acquisition.urllib.request.urlopen", side_effect=fake_urlopen):
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=3)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(client.request_log), 2)
        self.assertEqual(sleep_calls, [1.5])

    def test_retry_after_accepts_seconds_and_http_dates_with_bounded_backoff(self):
        now = dt.datetime(2026, 12, 8, 12, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(retry_after_seconds("90", now=now), 90.0)
        self.assertEqual(
            retry_after_seconds("Tue, 08 Dec 2026 12:02:00 GMT", now=now),
            120.0,
        )
        self.assertEqual(retry_backoff_seconds(429, 1, "10"), 60.0)
        self.assertEqual(retry_backoff_seconds(500, 2), 6.0)
        self.assertEqual(retry_backoff_seconds(429, 8), 7680.0)

    def test_funding_failure_preserves_candles_and_does_not_block_next_symbol(self):
        class FakeClient:
            def __init__(self):
                self.request_log = []

            def get_json(self, path, params=None):
                params = params or {}
                symbol = params.get("symbol", "A_USDT")
                if path.startswith("/api/v1/contract/kline/"):
                    payload = {
                        "success": True, "code": 0,
                        "data": {
                            "time": [86400], "open": [10], "high": [12], "low": [9],
                            "close": [11], "vol": [5], "amount": [55],
                        },
                    }
                elif path == "/api/v1/contract/funding_rate/history":
                    if symbol == "A_USDT":
                        meta = {
                            "event": "request_attempt", "outcome": "FAILED",
                            "url": "https://api.mexc.com" + path, "http_status": 500,
                            "response_body_sha256": "failure", "attempt": 2,
                        }
                        self.request_log.append(meta)
                        raise AcquisitionError("HTTP 500 after bounded retries")
                    payload = {
                        "success": True, "code": 0,
                        "data": {"pageSize": 1000, "totalCount": 0, "totalPage": 0,
                                 "currentPage": 1, "resultList": []},
                    }
                else:
                    raise AssertionError(path)
                raw = json.dumps(payload, sort_keys=True).encode()
                meta = {
                    "event": "request_attempt", "outcome": "SUCCESS",
                    "url": "https://api.mexc.com" + path, "http_status": 200,
                    "response_sha256": "test", "response_bytes": len(raw), "attempt": 1,
                }
                self.request_log.append(meta)
                return payload, raw, meta

        client = FakeClient()
        instruments = [
            {"symbol": symbol, "future_type": 1, "state": 0, "state_label": "ENABLED",
             "opening_time_ms": None, "opening_time_utc": None}
            for symbol in ("A_USDT", "B_USDT")
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir)
            first = acquisition_for_symbol(client, instruments[0], 86400, 172800, output, io.StringIO())
            second = acquisition_for_symbol(client, instruments[1], 86400, 172800, output, io.StringIO())
            self.assertEqual(first["candle_source_status"], "COMPLETED")
            self.assertEqual(first["funding_source_status"], "FAILED")
            self.assertTrue((output / first["candle_file"]).is_file())
            self.assertEqual(second["instrument_execution_status"], "COMPLETED")
            self.assertEqual(second["candle_source_status"], "COMPLETED")
            self.assertEqual(second["funding_source_status"], "COMPLETED")

    def test_mexc_application_510_is_logged_and_retried_like_rate_limit(self):
        url = "https://api.mexc.com/api/v1/contract/funding_rate/history?symbol=A_USDT"

        class FakeResponse(io.BytesIO):
            status = 200
            headers = {"Content-Type": "application/json", "Date": "Tue, 08 Dec 2026 12:00:00 GMT"}

            def __init__(self, body):
                super().__init__(body)

            def geturl(self):
                return url

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                self.close()

        limited = json.dumps({
            "success": False, "code": 510, "message": "rate limited", "data": {}
        }).encode()
        accepted = json.dumps({
            "success": True, "code": 0, "data": {"ok": True}
        }).encode()
        client = MEXCClient()
        with patch("mexc_point_in_time_acquisition.urllib.request.urlopen",
                   side_effect=[FakeResponse(limited), FakeResponse(accepted)]), \
             patch("mexc_point_in_time_acquisition.time.sleep") as sleep:
            payload, _, _ = client.get_json(
                "/api/v1/contract/funding_rate/history", {"symbol": "A_USDT"}
            )
        self.assertTrue(payload["success"])
        self.assertEqual(len(client.request_log), 2)
        first, second = client.request_log
        self.assertEqual(first["http_status"], 200)
        self.assertEqual(first["mexc_response_code"], "510")
        self.assertEqual(first["error_class"], "MEXC_RATE_LIMIT_RESPONSE")
        self.assertEqual(first["outcome"], "FAILED")
        self.assertEqual(first["retry_delay_seconds"], 60.0)
        self.assertEqual(second["outcome"], "SUCCESS")
        sleep.assert_any_call(60.0)
        self.assertEqual(sleep.call_args_list[0].args, (60.0,))

    def test_http_500_attempt_is_logged_and_does_not_disable_route(self):
        url = "https://api.mexc.com/api/v1/contract/funding_rate/history?symbol=A_USDT"
        error = urllib.error.HTTPError(
            url, 500, "Internal Server Error", {"Retry-After": "0"},
            io.BytesIO(b"temporary upstream failure"),
        )

        class FakeResponse(io.BytesIO):
            status = 200
            headers = {"Content-Type": "application/json", "Date": "Mon, 07 Dec 2026 18:00:00 GMT"}

            def geturl(self):
                return url

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                self.close()

        response_body = json.dumps({"success": True, "code": 0, "data": {}}).encode()
        client = MEXCClient()
        with patch("mexc_point_in_time_acquisition.urllib.request.urlopen",
                   side_effect=[error, FakeResponse(response_body)]), \
             patch("mexc_point_in_time_acquisition.time.sleep"):
            payload, _, _ = client.get_json("/api/v1/contract/funding_rate/history", {"symbol": "A_USDT"})
        self.assertTrue(payload["success"])
        self.assertEqual(len(client.request_log), 2)
        self.assertEqual(client.request_log[0]["http_status"], 500)
        self.assertEqual(client.request_log[0]["retry_after"], "0")
        self.assertEqual(client.request_log[0]["outcome"], "FAILED")
        self.assertEqual(client.request_log[1]["outcome"], "SUCCESS")
        self.assertFalse(client.failed_routes)

    def test_resume_loader_rejects_mismatched_parent_and_corrupt_coverage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            instrument = {
                "symbol": "A_USDT", "future_type": 1, "future_type_label": "PERPETUAL",
                "state": 0, "state_label": "ENABLED", "opening_time_ms": None,
                "opening_time_utc": None, "raw_fields": {"symbol": "A_USDT"},
            }
            snapshot = {
                "snapshot_id": "snapshot-1", "observed_at_utc": "2026-12-07T00:00:00Z",
                "source_commit_sha": "source-sha", "summary": {
                    "future_type_unknown_records": 0, "perpetual_records": 1,
                }, "instruments": [instrument],
            }
            snapshot_path = root / "catalogue_snapshot.jsonl.gz"
            write_snapshot_jsonl(snapshot_path, snapshot)
            snapshot_manifest = {
                "source_commit_sha": "source-sha",
                "snapshot_file": {
                    "path": "catalogue_snapshot.jsonl.gz",
                    "bytes": snapshot_path.stat().st_size,
                    "sha256": __import__("hashlib").sha256(snapshot_path.read_bytes()).hexdigest(),
                },
            }
            write_json(root / "catalogue_snapshot_manifest.json", snapshot_manifest)
            coverage_path = root / "coverage.csv"
            with coverage_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=["symbol", "instrument_execution_status"])
                writer.writeheader()
                writer.writerow({"symbol": "A_USDT", "instrument_execution_status": "FAILED"})
            requests_path = root / "source_requests.jsonl"
            requests_path.write_text("", encoding="utf-8")
            descriptor = lambda path: {
                "path": path.name, "bytes": path.stat().st_size,
                "sha256": __import__("hashlib").sha256(path.read_bytes()).hexdigest(),
            }
            write_json(root / "manifest.json", {
                "run_id": "123", "source_commit_sha": "source-sha",
                "script_sha256": "a" * 64,
                "requested_start_utc": "1970-01-02T00:00:00Z",
                "requested_end_exclusive_utc": "1970-01-03T00:00:00Z",
                "catalogue_snapshot_id": "snapshot-1",
                "coverage_file": descriptor(coverage_path),
                "source_requests_file": descriptor(requests_path),
            })
            with self.assertRaises(AcquisitionError):
                load_resume_state(
                    root, "123", "different-source", "a" * 64, "b" * 64, 86400, 172800
                )
            loaded = load_resume_state(
                root, "123", "source-sha", "a" * 64, "b" * 64, 86400, 172800
            )
            self.assertEqual(len(loaded[1]), 1)
            self.assertIn("A_USDT", loaded[2])
            coverage_path.write_text("symbol\nA_USDT\nCORRUPTED\n", encoding="utf-8")
            with self.assertRaises(AcquisitionError):
                load_resume_state(
                    root, "123", "source-sha", "a" * 64, "b" * 64, 86400, 172800
                )

    def test_resume_source_rejects_hash_mismatch_instead_of_reusing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            output = root / "recovery"
            output.mkdir()
            source = root / "prior" / "candles" / "A_USDT.csv.gz"
            source.parent.mkdir(parents=True)
            write_gzip_csv(source, ["time", "open", "high", "low", "close", "vol", "amount"], [{
                "time": 86400, "open": 10, "high": 12, "low": 9, "close": 11, "vol": 2, "amount": 20,
            }])
            row = {
                "symbol": "A_USDT", "instrument_execution_status": "PARTIAL_SOURCE_FAILURE",
                "candle_source_status": "COMPLETED", "candle_file": "candles/A_USDT.csv.gz",
                "candle_file_sha256": "0" * 64, "effective_start_utc": "1970-01-02T00:00:00Z",
                "candle_rows": 1, "candle_first_utc": "1970-01-02T00:00:00Z",
                "candle_last_utc": "1970-01-02T00:00:00Z",
            }
            instrument = {"symbol": "A_USDT"}
            reused, disposition = reuse_prior_source(
                root / "prior", output, row, instrument, "candle", 86400, 172800
            )
            self.assertIsNone(reused)
            self.assertIn("REJECTED_PRIOR_SOURCE", disposition)
            self.assertFalse((output / "candles" / "A_USDT.csv.gz").exists())


    def test_resume_preserves_and_revalidates_quarantine_evidence(self):
        import hashlib

        with tempfile.TemporaryDirectory() as temp_dir:
            base = pathlib.Path(temp_dir)
            prior = base / "prior"
            output = base / "output"
            prior.mkdir()
            output.mkdir()
            candle_path = prior / "candles" / "A_USDT.csv.gz"
            write_gzip_csv(candle_path, KLINE_COLUMNS, [{
                "time": 86400, "open": 10, "high": 12, "low": 9,
                "close": 11, "vol": 2, "amount": 20,
            }])
            quarantine_path = prior / "quarantine" / "A_USDT.daily_kline.jsonl"
            quarantine_path.parent.mkdir(parents=True)
            quarantine_record = {
                "symbol": "A_USDT", "time": 172800, "time_utc": "1970-01-03T00:00:00Z",
                "row_index": 1, "reason": "HIGH_BELOW_OPEN_CLOSE_OR_LOW",
                "raw_ohlcv": {"open": 11, "high": 10, "low": 9, "close": 12, "vol": 5},
            }
            quarantine_path.write_text(json.dumps(quarantine_record, sort_keys=True) + "\n")
            capture_path = prior / "raw" / "validation_failures" / "A_USDT.daily_kline.86400.bin"
            capture_path.parent.mkdir(parents=True)
            capture_bytes = b'{"success":true,"code":0,"data":{"raw":"captured"}}'
            capture_path.write_bytes(capture_bytes)
            capture = {
                "capture_path": "raw/validation_failures/A_USDT.daily_kline.86400.bin",
                "raw_response_sha256": hashlib.sha256(capture_bytes).hexdigest(),
                "capture_sha256": hashlib.sha256(capture_bytes).hexdigest(),
                "raw_response_bytes": len(capture_bytes), "capture_truncated": False,
                "quarantined_row_count": 1,
                "quarantined_reason_counts": {"HIGH_BELOW_OPEN_CLOSE_OR_LOW": 1},
            }
            coverage = {
                "symbol": "A_USDT",
                "candle_source_status": "COMPLETED",
                "candle_file": "candles/A_USDT.csv.gz",
                "candle_file_sha256": hashlib.sha256(candle_path.read_bytes()).hexdigest(),
                "effective_start_utc": "1970-01-02T00:00:00Z",
                "candle_rows": 1,
                "candle_first_utc": "1970-01-02T00:00:00Z",
                "candle_last_utc": "1970-01-02T00:00:00Z",
                "candle_validation_status": "PARTIAL_ROW_QUARANTINE",
                "candle_quarantined_rows": 1,
                "candle_quarantine_file": "quarantine/A_USDT.daily_kline.jsonl",
                "candle_quarantine_file_sha256": hashlib.sha256(quarantine_path.read_bytes()).hexdigest(),
                "candle_quarantine_reason_counts": json.dumps({"HIGH_BELOW_OPEN_CLOSE_OR_LOW": 1}),
                "candle_raw_validation_captures": json.dumps([capture]),
            }
            instrument = {"symbol": "A_USDT"}
            reused, disposition = reuse_prior_source(
                prior, output, coverage, instrument, "candle", 86400, 259200
            )

            self.assertEqual(disposition, "REUSED_VALIDATED")
            self.assertIsNotNone(reused)
            self.assertEqual(reused["candle_quarantined_rows"], 1)
            self.assertEqual(reused["candle_validation_status"], "PARTIAL_ROW_QUARANTINE")
            copied_quarantine = output / reused["candle_quarantine_file"]
            copied_capture = output / capture["capture_path"]
            self.assertTrue(copied_quarantine.is_file())
            self.assertTrue(copied_capture.is_file())
            self.assertEqual(hashlib.sha256(copied_quarantine.read_bytes()).hexdigest(),
                             reused["candle_quarantine_file_sha256"])
            self.assertEqual(hashlib.sha256(copied_capture.read_bytes()).hexdigest(),
                             capture["capture_sha256"])

            output_corrupt = base / "output-corrupt"
            output_corrupt.mkdir()
            quarantine_path.write_text("{}\n", encoding="utf-8")
            rejected, reason = reuse_prior_source(
                prior, output_corrupt, coverage, instrument, "candle", 86400, 259200
            )
            self.assertIsNone(rejected)
            self.assertIn("quarantine file", reason.lower())

    def test_resume_reuses_verified_sources_without_new_market_requests(self):
        import hashlib
        from argparse import Namespace

        with tempfile.TemporaryDirectory() as temp_dir:
            base = pathlib.Path(temp_dir)
            prior = base / "prior"
            output = base / "recovery"
            prior.mkdir()
            output.mkdir()
            instrument = {
                "symbol": "A_USDT", "future_type": 1, "future_type_label": "PERPETUAL",
                "state": 0, "state_label": "ENABLED", "opening_time_ms": None,
                "opening_time_utc": None, "raw_fields": {"symbol": "A_USDT", "futureType": 1},
            }
            snapshot = {
                "snapshot_id": "snapshot-1", "observed_at_utc": "1970-01-02T00:00:00Z",
                "source_commit_sha": "source-sha", "summary": {
                    "future_type_unknown_records": 0, "perpetual_records": 1,
                }, "instruments": [instrument],
            }
            snapshot_path = prior / "catalogue_snapshot.jsonl.gz"
            write_snapshot_jsonl(snapshot_path, snapshot)
            snapshot_manifest = {
                "source_commit_sha": "source-sha",
                "snapshot_file": {
                    "path": "catalogue_snapshot.jsonl.gz",
                    "bytes": snapshot_path.stat().st_size,
                    "sha256": hashlib.sha256(snapshot_path.read_bytes()).hexdigest(),
                },
            }
            write_json(prior / "catalogue_snapshot_manifest.json", snapshot_manifest)

            candle_path = prior / "candles" / "A_USDT.csv.gz"
            write_gzip_csv(candle_path, ["time", "open", "high", "low", "close", "vol", "amount"], [{
                "time": 86400, "open": 10, "high": 12, "low": 9, "close": 11, "vol": 2, "amount": 20,
            }])
            funding_path = prior / "funding" / "A_USDT.csv.gz"
            write_gzip_csv(funding_path, ["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"], [{
                "symbol": "A_USDT", "settle_time_ms": 86400000,
                "settle_time_utc": "1970-01-02T00:00:00Z", "funding_rate": 0.0001,
            }])
            coverage = {
                "symbol": "A_USDT", "future_type": 1, "state_at_catalogue_snapshot": 0,
                "state_label_at_catalogue_snapshot": "ENABLED", "opening_time_utc": "",
                "instrument_execution_status": "COMPLETED",
                "candle_source_status": "COMPLETED", "funding_source_status": "COMPLETED",
                "requested_start_utc": "1970-01-02T00:00:00Z",
                "effective_start_utc": "1970-01-02T00:00:00Z",
                "end_exclusive_utc": "1970-01-03T00:00:00Z",
                "opening_time_known": "False", "partial_opening_day_excluded": "False",
                "candle_rows": 1, "candle_first_utc": "1970-01-02T00:00:00Z",
                "candle_last_utc": "1970-01-02T00:00:00Z", "candle_requested_days": 1,
                "candle_missing_leading_days_before_first_bar": 0, "candle_missing_internal_days": 0,
                "candle_unobserved_trailing_days_after_last_bar": 0,
                "candle_trailing_boundary_interpretation": "UNKNOWN",
                "candle_coverage_status": "CONTIGUOUS_RETURNED_RANGE; REQUEST_BOUNDARIES_UNCLASSIFIED",
                "candle_requests": 1, "candle_file": "candles/A_USDT.csv.gz",
                "candle_file_sha256": hashlib.sha256(candle_path.read_bytes()).hexdigest(),
                "funding_rows": 1, "funding_total_count_reported": 1, "funding_total_pages_reported": 1,
                "funding_first_settle_utc": "1970-01-02T00:00:00Z",
                "funding_last_settle_utc": "1970-01-02T00:00:00Z",
                "funding_requests": 1, "funding_duplicate_rows": 0, "funding_count_reconciliation": "PASS",
                "funding_file": "funding/A_USDT.csv.gz",
                "funding_file_sha256": hashlib.sha256(funding_path.read_bytes()).hexdigest(),
                "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
            }
            coverage_path = prior / "coverage.csv"
            with coverage_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(coverage))
                writer.writeheader()
                writer.writerow(coverage)
            requests_path = prior / "source_requests.jsonl"
            requests_path.write_text("", encoding="utf-8")
            descriptor = lambda path: {
                "path": path.name, "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            write_json(prior / "manifest.json", {
                "run_id": "123", "source_commit_sha": "source-sha", "script_sha256": "a" * 64,
                "requested_start_utc": "1970-01-02T00:00:00Z",
                "requested_end_exclusive_utc": "1970-01-03T00:00:00Z",
                "catalogue_snapshot_id": "snapshot-1",
                "coverage_file": descriptor(coverage_path),
                "source_requests_file": descriptor(requests_path),
            })

            with patch.dict("os.environ", {"GITHUB_SHA": "recovery-code-sha", "GITHUB_RUN_ID": "456"}):
                result = run_historical(Namespace(
                    output_dir=str(output), start_utc="1970-01-02T00:00:00Z",
                    end_utc="1970-01-03T00:00:00Z", resume_from=str(prior),
                    resume_run_id="123", resume_source_commit="source-sha",
                    resume_script_sha256="a" * 64, resume_artifact_sha256="b" * 64,
                ))
            with (output / "coverage.csv").open("r", encoding="utf-8", newline="") as stream:
                recovered = next(csv.DictReader(stream))
            recovered_manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(result, 0)
            self.assertEqual(recovered["instrument_execution_status"], "COMPLETED")
            self.assertEqual(recovered["candle_source_status"], "REUSED_VALIDATED")
            self.assertEqual(recovered["funding_source_status"], "REUSED_VALIDATED")
            self.assertEqual(recovered["candle_resume_disposition"], "REUSED_VALIDATED")
            self.assertEqual(recovered["funding_resume_disposition"], "REUSED_VALIDATED")
            self.assertEqual(recovered_manifest["parent_run_id"], "123")
            self.assertEqual(recovered_manifest["parent_artifact_sha256"], "b" * 64)
            self.assertEqual(recovered_manifest["source_commit_sha"], "recovery-code-sha")
            self.assertEqual(recovered_manifest["catalogue_snapshot_source_commit_sha"], "source-sha")
            self.assertEqual(recovered_manifest["opening_time_known_count"], 0)
            self.assertEqual(recovered_manifest["requests_logged"], 0)
            self.assertTrue((output / recovered["candle_file"]).is_file())
            self.assertTrue((output / recovered["funding_file"]).is_file())

            _, second_generation_instruments, second_generation_coverage, second_parent = load_resume_state(
                output,
                "456",
                "recovery-code-sha",
                recovered_manifest["script_sha256"],
                "c" * 64,
                86400,
                172800,
            )
            self.assertEqual(len(second_generation_instruments), 1)
            self.assertEqual(len(second_generation_coverage), 1)
            self.assertEqual(second_parent["source_commit_sha"], "recovery-code-sha")
            self.assertEqual(second_parent["catalogue_snapshot_id"], "snapshot-1")


    def test_recovery_workflow_is_locked_to_exact_owner_issue_and_parent(self):
        repository_root = pathlib.Path(__file__).resolve().parents[1]
        workflow_path = repository_root / ".github" / "workflows" / "mexc-historical-data-recovery.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        required = (
            "github.event.issue.number == 41",
            "github.event.issue.title == 'MEXC historical data recovery dispatch — parent run 47891620454'",
            "github.event.comment.author_association == 'OWNER'",
            "github.event.comment.user.login == 'takenthatusernameis-collab'",
            "github.event.comment.body == '/mexc-historical-data-recovery-47891620454'",
            "47891620454",
            "16093330893",
            "43a936f03b584f1a3ae1fedd1fcf4552f43a8930d125fd11bbb354806de837ca",
            "data/mexc/recovery_dispatches/47891620454.json",
            "state\":\"closed",
            "2021-01-01T00:00:00Z",
            "2026-12-08T00:00:00Z",
        )
        for expected in required:
            self.assertIn(expected, workflow)
        self.assertNotIn("workflow_dispatch:", workflow)
        self.assertNotIn("/mexc-historical-data-acquisition", workflow)


if __name__ == "__main__":
    unittest.main()
