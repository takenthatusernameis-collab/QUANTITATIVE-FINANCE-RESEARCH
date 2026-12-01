import io
import math
import tempfile
import unittest
import zipfile
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import parse_qs
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from research import eia_ngs_source_preflight as eia


class EIANaturalGasSourcePreflightTests(unittest.TestCase):

    def _alfred_target_fixture(self):
        regional={"east":100.0,"midwest":200.0,"mountain":50.0,"pacific":40.0,"south_central":150.0}
        weeks=[{"date":"2015-12-04","values":regional}]
        dates=["2015-12-10","2015-12-11","2015-12-14","2015-12-15","2015-12-16","2015-12-17"]
        prices=[{"date":d,"value":3.0+i*0.1} for i,d in enumerate(dates)]
        availability=dict(zip(dates,["2015-12-11","2015-12-14","2015-12-15","2015-12-16","2015-12-17","2015-12-18"]))
        return weeks,dates,prices,availability

    def test_dhhngsp_parser_accepts_both_date_and_value_aliases(self):
        for dcol in ("period_start_date","observation_date"):
            for vcol in ("DHHNGSP","value"):
                payload=f"{dcol},{vcol},realtime_start_date\n2015-12-03,3.10,2015-12-04\n".encode()
                rows,headers=eia.parse_dhhngsp_initial_release_rows(payload)
                self.assertIn(dcol,headers)
                self.assertEqual(rows[0]["value"],Decimal("3.10"))
                self.assertEqual(rows[0]["observation_date"],"2015-12-03")

    def test_dhhngsp_parser_rejects_missing_or_ambiguous_columns(self):
        with self.assertRaisesRegex(ValueError,"observation-date"):
            eia.parse_dhhngsp_initial_release_rows(b"date,value,realtime_start_date\n2015-12-03,3.1,2015-12-04\n")
        with self.assertRaisesRegex(ValueError,"exactly one observation-date"):
            eia.parse_dhhngsp_initial_release_rows(b"period_start_date,observation_date,DHHNGSP,realtime_start_date\n2015-12-03,2015-12-03,3.1,2015-12-04\n")
        with self.assertRaisesRegex(ValueError,"exactly one DHHNGSP value"):
            eia.parse_dhhngsp_initial_release_rows(b"observation_date,DHHNGSP,value,realtime_start_date\n2015-12-03,3.1,3.1,2015-12-04\n")

    def test_dhhngsp_parser_rejects_invalid_dates_nonfinite_values_and_duplicates(self):
        cases=[
            (b"observation_date,DHHNGSP,realtime_start_date\nnot-a-date,3.1,2015-12-04\n","invalid ISO date"),
            (b"observation_date,DHHNGSP,realtime_start_date\n2015-12-03,NaN,2015-12-04\n","non-finite"),
            (b"observation_date,DHHNGSP,realtime_start_date\n2015-12-03,-1.0,2015-12-04\n","negative"),
            (b"observation_date,DHHNGSP,realtime_start_date\n2015-12-03,3.1,2015-12-04\n2015-12-03,3.2,2015-12-05\n","duplicate"),
        ]
        for payload,message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError,message):
                    eia.parse_dhhngsp_initial_release_rows(payload)


    def test_dhhngsp_parser_marks_zero_and_blank_values_without_fabricating_prices(self):
        payload=(
            "period_start_date,DHHNGSP,realtime_start_date\n"
            "2018-01-05,0.00,2018-01-10\n"
            "2018-01-15,,2018-01-24\n"
        ).encode()
        rows,_=eia.parse_dhhngsp_initial_release_rows(payload)
        self.assertEqual(rows[0]["value"],Decimal("0.00"))
        self.assertEqual(rows[0]["value_status"],"zero_first_release_unusable_for_log")
        self.assertEqual(rows[1]["value"],None)
        self.assertEqual(rows[1]["value_status"],"missing_blank")

    def test_dhhngsp_reconciliation_distinguishes_noncurrent_missing_rows_from_invalid_current_values(self):
        rows=[
            {"observation_date":"2015-12-10","realtime_start_date":"2015-12-11","value":Decimal("0.00"),"value_status":"zero_first_release_unusable_for_log"},
            {"observation_date":"2015-12-11","realtime_start_date":"2015-12-14","value":None,"value_status":"missing_blank"},
            {"observation_date":"2015-12-12","realtime_start_date":"2015-12-14","value":None,"value_status":"missing_blank"},
            {"observation_date":"2015-12-13","realtime_start_date":"2015-12-14","value":Decimal("3.20"),"value_status":"valid"},
        ]
        current=[
            {"date":"2015-12-10","value":3.10},
            {"date":"2015-12-12","value":3.20},
            {"date":"2015-12-13","value":3.30},
        ]
        result=eia.reconcile_dhhngsp_initial_release(rows,current)
        self.assertEqual(result["missing_value_count"],1)
        self.assertEqual(result["missing_value_dates"],["2015-12-12"])
        self.assertEqual(result["invalid_target_value_count"],1)
        self.assertEqual(result["blank_missing_value_count"],2)
        self.assertEqual(result["zero_sentinel_value_count"],1)
        self.assertEqual(result["zero_sentinel_current_snapshot_comparison_count"],1)
        self.assertEqual(result["zero_sentinel_current_snapshot_comparisons"][0]["current_snapshot_value"],"3.1")
        self.assertEqual(result["noncurrent_missing_value_count"],1)
        self.assertFalse(result["complete_current_snapshot_date_coverage"])

    def test_dhhngsp_reconciliation_reports_revision_differences_and_tracking_backfill(self):
        rows=[
            {"observation_date":"2014-12-10","realtime_start_date":"2014-12-16","value":Decimal("3.00")},
            {"observation_date":"2014-12-17","realtime_start_date":"2014-12-17","value":Decimal("3.10")},
            {"observation_date":"2014-12-18","realtime_start_date":"2014-12-19","value":Decimal("3.20")},
        ]
        current=[{"date":"2014-12-17","value":3.10},{"date":"2014-12-18","value":3.25}]
        result=eia.reconcile_dhhngsp_initial_release(rows,current)
        self.assertEqual(result["initial_release_backfill_rows_on_or_before_boundary"],2)
        self.assertEqual(result["exact_value_matches"],1)
        self.assertEqual(result["changed_value_count"],1)
        self.assertEqual(result["missing_current_snapshot_date_count"],0)
        self.assertEqual(result["release_lag_distribution_days"]["same_day_count"],1)
        self.assertTrue(result["complete_current_snapshot_date_coverage"])
        self.assertEqual(rows[2]["value"],Decimal("3.20"))

    def test_dhhngsp_reconciliation_reports_missing_values_dates_and_nonmonotone_vintages(self):
        rows=[
            {"observation_date":"2014-12-17","realtime_start_date":"2014-12-18","value":None},
            {"observation_date":"2014-12-19","realtime_start_date":"2014-12-19","value":Decimal("3.20")},
            {"observation_date":"2014-12-22","realtime_start_date":"2014-12-18","value":Decimal("3.30")},
        ]
        current=[{"date":"2014-12-17","value":3.10},{"date":"2014-12-18","value":3.15},
                 {"date":"2014-12-19","value":3.20},{"date":"2014-12-22","value":3.30}]
        result=eia.reconcile_dhhngsp_initial_release(rows,current)
        self.assertEqual(result["missing_current_snapshot_date_count"],1)
        self.assertEqual(result["missing_value_count"],1)
        self.assertEqual(result["non_monotone_realtime_start_sequence_count"],1)
        self.assertFalse(result["complete_current_snapshot_date_coverage"])

    def test_initial_release_target_requires_six_post_event_vintages_and_exactly_five_returns(self):
        weeks,dates,prices,availability=self._alfred_target_fixture()
        result=eia.build_spot_forecast_window_audit(
            weeks,prices,availability_by_date=availability,tracking_boundary=eia.ALFRED_TRACKING_BOUNDARY,
            target_vintage="ALFRED_INITIAL_RELEASE_ONLY_DATE_LEVEL")
        self.assertEqual(result["complete_forecast_window_count"],1)
        self.assertEqual(result["target_return_count"],5)
        self.assertEqual(result["sample_rows"][0]["initial_release_dates"],list(availability.values()))
        expected=sum(math.log(prices[i+1]["value"]/prices[i]["value"])**2 for i in range(5))
        self.assertAlmostEqual(result["sample_rows"][0]["realized_variance"],expected)

    def test_initial_release_target_excludes_same_day_vintage(self):
        weeks,dates,prices,availability=self._alfred_target_fixture()
        availability[dates[0]]="2015-12-10"
        result=eia.build_spot_forecast_window_audit(
            weeks,prices,availability_by_date=availability,tracking_boundary=eia.ALFRED_TRACKING_BOUNDARY,
            target_vintage="ALFRED_INITIAL_RELEASE_ONLY_DATE_LEVEL",allow_empty=True)
        self.assertEqual(result["complete_forecast_window_count"],0)
        self.assertEqual(result["same_day_or_pre_event_vintage_windows_excluded"],1)

    def test_initial_release_target_excludes_tracking_boundary_backfill(self):
        weeks,dates,prices,availability=self._alfred_target_fixture()
        availability[dates[1]]="2014-12-17"
        result=eia.build_spot_forecast_window_audit(
            weeks,prices,availability_by_date=availability,tracking_boundary=eia.ALFRED_TRACKING_BOUNDARY,
            target_vintage="ALFRED_INITIAL_RELEASE_ONLY_DATE_LEVEL",allow_empty=True)
        self.assertEqual(result["complete_forecast_window_count"],0)
        self.assertEqual(result["pre_tracking_backfill_windows_excluded"],1)

    def test_initial_release_target_excludes_missing_daily_observation(self):
        weeks,dates,prices,availability=self._alfred_target_fixture()
        incomplete=[item for item in prices if item["date"]!=dates[2]]
        result=eia.build_spot_forecast_window_audit(
            weeks,incomplete,availability_by_date=availability,tracking_boundary=eia.ALFRED_TRACKING_BOUNDARY,
            target_vintage="ALFRED_INITIAL_RELEASE_ONLY_DATE_LEVEL",allow_empty=True)
        self.assertEqual(result["complete_forecast_window_count"],0)
        self.assertEqual(result["missing_or_incomplete_spot_target_windows_excluded"],1)

    def test_dhhngsp_preflight_selects_all_vintages_and_saves_zip_before_parse(self):
        from datetime import date
        from research import eia_ngs_source_preflight as module
        weeks,dates,prices,availability=self._alfred_target_fixture()
        availability["1997-01-07"]="2014-12-17"
        csv_payload=("period_start_date,DHHNGSP,realtime_start_date\n"
                     "1997-01-07,3.00,2014-12-17\n"+"".join(
            f'{d},{p["value"]:.2f},{availability[d]}\n' for d,p in zip(dates,prices))).encode()
        archive=io.BytesIO()
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("README.txt","DHHNGSP initial release only")
            z.writestr("DHHNGSP.csv",csv_payload)
        zip_bytes=archive.getvalue()
        options="".join(f'<option value="{v}">{v}</option>' for v in sorted(set(availability.values())))
        form=f"""<html><body><form name="form" action="/series/downloaddata?seid=DHHNGSP" method="post">
        <select name="form[units]"><option value="lin" selected>Dollars per Million BTU</option></select>
        <input type="text" name="form[obs_start_date]" value=""><input type="text" name="form[obs_end_date]" value="">
        <select name="form[selected_vintage_dates][]">{options}</select>
        <input type="text" name="form[entered_vintage_dates]" value="">
        <select name="form[file_type]"><option value="rtp">Observations by Real-Time Period</option><option value="initial">Observations, Initial Release Only</option></select>
        <select name="form[file_format]"><option value="xls">Excel</option><option value="csv">Zipped CSV</option></select>
        <input type="submit" name="form[download_data]" value="Download data"></form></body></html>""".encode()
        series=b"<html><body>DHHNGSP Daily Dollars per Million BTU 2014-12-10 2026-11-25</body></html>"
        release=b"<html><body>Natural Gas Spot and Futures Prices (NYMEX) 2014-12-17 2026-11-25</body></html>"
        calls=[]
        def resp(body,ctype,url):
            return SimpleNamespace(body=body,status=200,headers={"Content-Type":ctype},final_url=url)
        def fake(url,timeout,data=None,headers=None):
            calls.append((url,data))
            if data is not None: return resp(zip_bytes,"application/zip",url)
            if url==module.ALFRED_URLS["download_form"]: return resp(form,"text/html",url)
            if url==module.ALFRED_URLS["series_page"]: return resp(series,"text/html",url)
            if url==module.ALFRED_URLS["release_page"]: return resp(release,"text/html",url)
            raise AssertionError(url)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"dhhngsp.zip"
            parser=module.parse_dhhngsp_initial_release_rows
            def check_saved(payload, allow_empty=False):
                self.assertTrue(path.exists() and zipfile.is_zipfile(path))
                return parser(payload, allow_empty=allow_empty)
            with patch.object(module,"parse_dhhngsp_initial_release_rows",side_effect=check_saved):
                result=module.run_dhhngsp_alfred_preflight(
                    first_release_records=weeks,current_spot_observations=prices,
                    download_output_path=path,as_of_date=date(2015,12,18),fetcher=fake)
            self.assertEqual(result["execution_status"],"COMPLETED",result)
            self.assertEqual(result["csv"]["row_count"],7)
            self.assertEqual(result["target_window_audit"]["complete_forecast_window_count"],1)
            self.assertEqual(result["target_vintage_status"],"NOT_ACCEPTED")
            self.assertEqual(result["reconciliation"]["initial_release_backfill_rows_on_or_before_boundary"],1)
            submitted=parse_qs(next(data for _,data in calls if data is not None).decode())
            self.assertEqual(submitted["form[units]"],["lin"])
            self.assertEqual(submitted["form[file_type]"],["initial"])
            self.assertEqual(submitted["form[file_format]"],["csv"])
            self.assertEqual(submitted["form[obs_start_date]"],[eia.ALFRED_OBSERVATION_FIRST_DATE])
            self.assertEqual(submitted["form[obs_end_date]"],["2015-12-17"])
            self.assertEqual(submitted["form[download_data]"],["Download data"])
            self.assertEqual(submitted["form[selected_vintage_dates][]"],sorted(set(availability.values())))


    def test_alfred_vintage_chunking_respects_daily_limit_and_preserves_order(self):
        start=date(2014,12,10)
        vintages=[(start+timedelta(days=i)).isoformat() for i in range(451)]
        batches=eia.chunk_alfred_vintage_dates(vintages)
        self.assertEqual([len(batch) for batch in batches],[450,1])
        self.assertEqual([item for batch in batches for item in batch],vintages)
        with self.assertRaisesRegex(ValueError,"duplicates"):
            eia.chunk_alfred_vintage_dates([vintages[0],vintages[0]])
        with self.assertRaisesRegex(ValueError,"sorted"):
            eia.chunk_alfred_vintage_dates([vintages[1],vintages[0]])

    def test_dhhngsp_batch_merge_deduplicates_identical_rows_and_rejects_conflicts(self):
        row={"observation_date":"2015-12-10","realtime_start_date":"2015-12-11","value":Decimal("3.10")}
        merged,duplicates=eia.merge_dhhngsp_initial_release_batches([(1,[row]),(2,[dict(row)])])
        self.assertEqual(merged,[row])
        self.assertEqual(duplicates,1)
        conflicting={**row,"value":Decimal("3.11")}
        with self.assertRaisesRegex(ValueError,"conflicting duplicate"):
            eia.merge_dhhngsp_initial_release_batches([(1,[row]),(2,[conflicting])])

    def test_dhhngsp_preflight_batches_all_vintages_and_merges_exact_archives(self):
        from datetime import date
        from research import eia_ngs_source_preflight as module
        weeks,dates,prices,availability=self._alfred_target_fixture()
        start=date(2014,12,10)
        vintages=[(start+timedelta(days=i)).isoformat() for i in range(451)]
        availability.update({
            dates[0]:vintages[400],
            dates[1]:vintages[401],
            dates[2]:vintages[402],
            dates[3]:vintages[-1],
            dates[4]:vintages[-1],
            dates[5]:vintages[-1],
        })
        options="".join(f'<option value="{value}">{value}</option>' for value in vintages)
        form=f"""<html><body><form name="form" action="/series/downloaddata?seid=DHHNGSP" method="post">
        <select name="form[units]"><option value="lin" selected>Dollars per Million BTU</option></select>
        <input type="text" name="form[obs_start_date]" value=""><input type="text" name="form[obs_end_date]" value="">
        <select name="form[selected_vintage_dates][]">{options}</select>
        <input type="text" name="form[entered_vintage_dates]" value="">
        <select name="form[file_type]"><option value="rtp">Observations by Real-Time Period</option><option value="initial">Observations, Initial Release Only</option></select>
        <select name="form[file_format]"><option value="xls">Excel</option><option value="csv">Zipped CSV</option></select>
        <input type="submit" name="form[download_data]" value="Download data"></form></body></html>""".encode()
        series=b"<html><body>DHHNGSP Daily Dollars per Million BTU 2014-12-10</body></html>"
        release=b"<html><body>Natural Gas Spot and Futures Prices (NYMEX) 2014-12-17</body></html>"
        backfill=[{"observation_date":"1997-01-07","realtime_start_date":"2014-12-17","value":Decimal("3.00")}]
        first_batch_rows=[
            {"observation_date":day,"realtime_start_date":availability[day],"value":Decimal(str(price["value"]))}
            for day,price in zip(dates[:3],prices[:3])
        ]
        second_batch_rows=[
            {"observation_date":day,"realtime_start_date":availability[day],"value":Decimal(str(price["value"]))}
            for day,price in zip(dates[3:],prices[3:])
        ]
        def make_zip(rows):
            csv_payload=("period_start_date,DHHNGSP,realtime_start_date\n"+"".join(
                f'{row["observation_date"]},{row["value"]:.2f},{row["realtime_start_date"]}\n'
                for row in rows
            )).encode()
            archive=io.BytesIO()
            with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                z.writestr("README.txt","DHHNGSP initial release only")
                z.writestr("DHHNGSP.csv",csv_payload)
            return archive.getvalue()
        first_zip=make_zip(backfill+first_batch_rows)
        second_zip=make_zip(second_batch_rows)
        calls=[]
        def resp(body,ctype,url):
            return SimpleNamespace(body=body,status=200,headers={"Content-Type":ctype},final_url=url)
        def fake(url,timeout,data=None,headers=None):
            if data is None:
                if url==module.ALFRED_URLS["download_form"]: return resp(form,"text/html",url)
                if url==module.ALFRED_URLS["series_page"]: return resp(series,"text/html",url)
                if url==module.ALFRED_URLS["release_page"]: return resp(release,"text/html",url)
                raise AssertionError(url)
            submitted=parse_qs(data.decode())
            selected=submitted["form[selected_vintage_dates][]"]
            calls.append(selected)
            if vintages[-1] in selected:
                return resp(second_zip,"application/zip",url)
            return resp(first_zip,"application/zip",url)
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)/"dhhngsp.zip"
            parser=module.parse_dhhngsp_initial_release_rows
            parsed_paths=[]
            def check_saved(payload,allow_empty=False):
                index=len(parsed_paths)+1
                archive_path=base.with_name(f"{base.stem}-batch-{index:03d}{base.suffix}")
                self.assertTrue(archive_path.exists() and zipfile.is_zipfile(archive_path))
                parsed_paths.append(archive_path)
                return parser(payload,allow_empty=allow_empty)
            with patch.object(module,"parse_dhhngsp_initial_release_rows",side_effect=check_saved):
                result=module.run_dhhngsp_alfred_preflight(
                    first_release_records=weeks,current_spot_observations=prices,
                    download_output_path=base,as_of_date=date(2026,12,1),fetcher=fake)
            self.assertEqual(result["execution_status"],"COMPLETED",result)
            self.assertEqual(result["download_request"]["selected_vintage_date_count"],451)
            self.assertEqual(result["download_request"]["batch_sizes"],[450,1])
            self.assertEqual([len(batch) for batch in calls],[450,1])
            self.assertEqual([value for batch in calls for value in batch],vintages)
            self.assertEqual(result["csv"]["row_count"],7)
            self.assertEqual(result["csv"]["cross_batch_duplicate_observation_row_count"],0)
            self.assertEqual(result["csv"]["batch_row_counts"],[4,3])
            self.assertEqual(result["reconciliation"]["initial_release_backfill_rows_on_or_before_boundary"],1)
            self.assertEqual(result["target_window_audit"]["complete_forecast_window_count"],1)
            self.assertEqual(len(result["download"]["artifact_paths"]),2)
            self.assertTrue(all(path.exists() and zipfile.is_zipfile(path) for path in parsed_paths))


    def test_alfred_new_revised_helpers_select_exact_format_and_parse_vintage_columns(self):
        html=b"""<form><select name="form[file_type]">
        <option value="1">Observations by Vintage Date, All Observations</option>
        <option value="2">Observations by Vintage Date, New and Revised Observations Only</option>
        <option value="4" selected>Observations, Initial Release Only</option>
        </select></form>"""
        value=eia.alfred_option_value_for_label(
            html,"form[file_type]","Observations by Vintage Date, New and Revised Observations Only")
        self.assertEqual(value,"2")
        payload=(
            "observation_date,DHHNGSP_20180110,DHHNGSP_20200311\n"
            "2018-01-05,0.00,\n"
            "2020-02-26,,1.96\n"
        ).encode()
        headers,values,row_count=eia.parse_alfred_new_revised_vintage_values(
            payload,["2018-01-05","2020-02-26"],["2018-01-10","2020-03-11"])
        self.assertEqual(headers,["observation_date","DHHNGSP_20180110","DHHNGSP_20200311"])
        self.assertEqual(row_count,2)
        self.assertEqual(values["2018-01-05"]["2018-01-10"],"0.00")
        self.assertEqual(values["2020-02-26"]["2020-03-11"],"1.96")

    def test_dhhngsp_preflight_recovers_missing_values_only_from_exact_first_vintage(self):
        from datetime import date
        from research import eia_ngs_source_preflight as module
        weeks,dates,prices,_=self._alfred_target_fixture()
        vintages=["2015-12-11","2015-12-14","2015-12-16","2015-12-23"]
        availability={
            dates[0]:vintages[0],
            dates[1]:vintages[1],
            dates[2]:vintages[2],
            dates[3]:vintages[2],
            dates[4]:vintages[3],
            dates[5]:vintages[3],
        }
        options="".join(f'<option value="{value}">{value}</option>' for value in vintages)
        form=f"""<html><body><form name="form" action="/series/downloaddata?seid=DHHNGSP" method="post">
        <select name="form[units]"><option value="lin" selected>Dollars per Million BTU</option></select>
        <input type="text" name="form[obs_start_date]" value=""><input type="text" name="form[obs_end_date]" value="">
        <select name="form[selected_vintage_dates][]">{options}</select>
        <input type="text" name="form[entered_vintage_dates]" value="">
        <select name="form[file_type]">
          <option value="1">Observations by Vintage Date, All Observations</option>
          <option value="2">Observations by Vintage Date, New and Revised Observations Only</option>
          <option value="3">Observations by Real-Time Period</option>
          <option value="4" selected>Observations, Initial Release Only</option>
        </select>
        <select name="form[file_format]"><option value="xls">Excel</option><option value="csv">Zipped CSV</option></select>
        <input type="submit" name="form[download_data]" value="Download data"></form></body></html>""".encode()
        series=b"<html><body>DHHNGSP Daily Dollars per Million BTU 2014-12-10</body></html>"
        release=b"<html><body>Natural Gas Spot and Futures Prices (NYMEX) 2014-12-17</body></html>"
        initial_rows=[]
        for index,(day,price) in enumerate(zip(dates,prices)):
            value="0.00" if index==0 else ("" if index==1 else f'{price["value"]:.2f}')
            initial_rows.append((day,value,availability[day]))
        def make_zip(filename,csv_payload,readme):
            archive=io.BytesIO()
            with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                z.writestr("README.txt",readme)
                z.writestr(filename,csv_payload.encode())
            return archive.getvalue()
        initial_csv="period_start_date,DHHNGSP,realtime_start_date\n"+"".join(
            f"{day},{value},{realtime}\n" for day,value,realtime in initial_rows)
        initial_zip=make_zip("obs.,_initial_release_only.csv",initial_csv,"Initial Release Only")
        crosscheck_csv=(
            "observation_date,2015-12-11,2015-12-14\n"
            f'{dates[0]},{prices[0]["value"]:.2f},\n'
            f'{dates[1]},,{prices[1]["value"]:.2f}\n'
        )
        crosscheck_zip=make_zip("new_and_revised.csv",crosscheck_csv,"New and Revised Observations Only")
        requests=[]
        def resp(body,ctype,url):
            return SimpleNamespace(body=body,status=200,headers={"Content-Type":ctype},final_url=url)
        def fake(url,timeout,data=None,headers=None):
            if data is None:
                if url==module.ALFRED_URLS["download_form"]: return resp(form,"text/html",url)
                if url==module.ALFRED_URLS["series_page"]: return resp(series,"text/html",url)
                if url==module.ALFRED_URLS["release_page"]: return resp(release,"text/html",url)
                raise AssertionError(url)
            submitted=parse_qs(data.decode())
            file_type=submitted["form[file_type]"][0]
            selected=submitted["form[selected_vintage_dates][]"]
            requests.append((file_type,selected))
            if file_type=="4":
                return resp(initial_zip,"application/zip",url)
            if file_type=="2":
                return resp(crosscheck_zip,"application/zip",url)
            raise AssertionError(file_type)
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)/"alfred-dhhngsp-initial-release.zip"
            crosscheck_path=base.with_name(
                f"{base.stem}-new-revised-first-vintage-crosscheck{base.suffix}")
            parser=module.parse_alfred_download
            def check_archive_saved(payload):
                if payload==crosscheck_zip:
                    self.assertTrue(crosscheck_path.exists() and zipfile.is_zipfile(crosscheck_path))
                else:
                    self.assertTrue(base.exists() and zipfile.is_zipfile(base))
                return parser(payload)
            with patch.object(module,"parse_alfred_download",side_effect=check_archive_saved):
                result=module.run_dhhngsp_alfred_preflight(
                    first_release_records=weeks,current_spot_observations=prices,
                    download_output_path=base,as_of_date=date(2026,12,1),fetcher=fake)
            self.assertEqual(result["execution_status"],"COMPLETED",result)
            self.assertEqual(requests[0][0],"4")
            self.assertEqual(requests[1][0],"2")
            self.assertEqual(requests[1][1],["2015-12-11","2015-12-14"])
            crosscheck=result["new_revised_first_vintage_crosscheck"]
            self.assertEqual(crosscheck["status"],"COMPLETED",crosscheck)
            self.assertEqual(crosscheck["recovered_value_count"],2)
            self.assertEqual(result["reconciliation"]["missing_value_count"],0)
            self.assertEqual(result["reconciliation"]["recovered_from_new_revised_first_vintage_count"],2)
            self.assertEqual(result["target_window_audit"]["complete_forecast_window_count"],1)
            self.assertTrue(crosscheck_path.exists() and zipfile.is_zipfile(crosscheck_path))

    def test_wngsr_csv_extracts_release_timestamp_week_end_and_regions(self):
        raw = (
            '"Energy Information Administration"\n'
            '"Released: November 25, 2026 at 12:00 p.m. (eastern time) for the Week Ending November 20, 2026"\n'
            'Region,Stocks,Previous,Net Change\n'
            'East,919,938,-19\n'
            'Midwest,1117,1128,-11\n'
            'Mountain,264,265,-1\n'
            'Pacific,302,303,-1\n'
            'South Central,1256,1248,8\n'
            'Salt,332,323,9\n'
            'Nonsalt,924,925,-1\n'
            'Total,3858,3882,-24\n'
        ).encode()
        parsed = eia.parse_wngsr_csv(raw)
        self.assertEqual(parsed["release_timestamp_local"], "2026-11-25T12:00")
        self.assertEqual(parsed["release_timezone"], "America/New_York")
        self.assertEqual(parsed["week_ending"], "2026-11-20")
        self.assertEqual(parsed["region_row_count"], 8)
        self.assertIn("South Central", parsed["region_rows"])
        self.assertEqual(len(parsed["sha256"]), 64)

    def test_wngsr_csv_rejects_missing_release_metadata(self):
        with self.assertRaisesRegex(ValueError, "release timestamp"):
            eia.parse_wngsr_csv(b"Region,Stocks\nEast,100\n")

    def test_daily_spot_price_parser_maps_weekday_values_to_dates(self):
        html = b"""
        <table>
          <tr><th>Week Of</th><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th></tr>
          <tr><td>2026 Nov-23 to Nov-27</td><td>3.10</td><td>3.20</td><td>3.30</td><td>3.40</td><td>3.50</td></tr>
          <tr><td>2026 Nov-30 to Dec- 4</td><td>3.60</td><td>3.70</td><td></td><td></td><td></td></tr>
        </table>
        """
        parsed = eia.parse_spot_prices_html(html, min_observations=1)
        self.assertEqual(parsed["observation_count"], 7)
        self.assertEqual(parsed["first_date"], "2026-11-23")
        self.assertEqual(parsed["last_date"], "2026-12-01")
        self.assertEqual(parsed["duplicate_dates"], 0)
        with self.assertRaisesRegex(ValueError, "too few observations"):
            eia.parse_spot_prices_html(html)

    def test_daily_spot_price_parser_rejects_duplicate_dates(self):
        html = b"""
        <table>
          <tr><td>2026 Nov-23 to Nov-27</td><td>3.1</td><td>3.2</td><td>3.3</td><td>3.4</td><td>3.5</td></tr>
          <tr><td>2026 Nov-23 to Nov-27</td><td>3.1</td><td>3.2</td><td>3.3</td><td>3.4</td><td>3.5</td></tr>
        </table>
        """
        with self.assertRaisesRegex(ValueError, "duplicate daily observations"):
            eia.parse_spot_prices_html(html)


    def test_daily_price_parser_returns_contract_observations(self):
        html = b"""
        <table>
          <tr><th>Week Of</th><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th></tr>
          <tr><td>2024 Jan-15 to Jan-19</td><td>3.0</td><td>3.1</td><td>3.2</td><td>3.3</td><td>3.4</td></tr>
        </table>
        """
        parsed = eia.parse_daily_price_html(html, label="NYMEX Contract 1", min_observations=1)
        self.assertEqual(parsed["observation_count"], 5)
        self.assertEqual(parsed["first_date"], "2024-01-15")
        self.assertEqual(parsed["last_date"], "2024-01-19")
        self.assertEqual(parsed["observations"][3]["value"], 3.3)

    def test_45_day_constant_maturity_interpolates_adjacent_contracts_across_contract_roll(self):
        dates = ["2024-01-15", "2024-01-29", "2024-01-30"]
        contracts = {
            1: [
                {"date": dates[0], "value": 3.0},
                {"date": dates[1], "value": 3.4},
                {"date": dates[2], "value": 3.5},
            ],
            2: [
                {"date": dates[0], "value": 4.0},
                {"date": dates[1], "value": 4.4},
                {"date": dates[2], "value": 4.5},
            ],
            3: [
                {"date": dates[0], "value": 5.0},
                {"date": dates[1], "value": 5.4},
                {"date": dates[2], "value": 5.5},
            ],
        }
        result = eia.build_constant_maturity_series(contracts, target_days=45)
        values = {item["date"]: item["value"] for item in result["observations"]}
        self.assertAlmostEqual(values["2024-01-15"], 3.0 + 28.0 / 29.0)
        self.assertAlmostEqual(values["2024-01-29"], 4.4 + 13.0 / 31.0)
        self.assertAlmostEqual(values["2024-01-30"], 3.5 + 14.0 / 31.0)
        self.assertEqual(result["interpolation_pair_counts"], {"1-2": 2, "2-3": 1})
        self.assertTrue(result["synthetic_not_executable"])

    def test_nymex_contract1_rolls_after_third_business_day_prior_expiry(self):
        self.assertEqual(eia._contract1_delivery_month(date(2024, 1, 29)), date(2024, 2, 1))
        self.assertEqual(eia._contract1_delivery_month(date(2024, 1, 30)), date(2024, 3, 1))
        self.assertEqual(eia._contract1_delivery_month(date(2024, 3, 26)), date(2024, 4, 1))
        self.assertEqual(eia._contract1_delivery_month(date(2024, 3, 27)), date(2024, 5, 1))

    def test_nymex_settlement_calendar_includes_good_friday_and_juneteenth(self):
        self.assertIn(date(2024, 3, 29), eia.nymex_settlement_holidays(2024))
        self.assertIn(date(2022, 6, 20), eia.nymex_settlement_holidays(2022))
        self.assertNotIn(date(2024, 10, 14), eia.nymex_settlement_holidays(2024))
        self.assertNotIn(date(2024, 11, 11), eia.nymex_settlement_holidays(2024))

    def test_federal_holiday_calendar_includes_thanksgiving_and_observed_july_fourth(self):
        self.assertIn(date(2015, 11, 26), eia.us_federal_holidays(2015))
        self.assertIn(date(2021, 7, 5), eia.us_federal_holidays(2021))
        self.assertIn(date(2024, 6, 19), eia.us_federal_holidays(2024))

    def test_forecast_window_audit_excludes_next_thanksgiving_release_and_keeps_clean_window(self):
        regional_values = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        records = [
            {"date": "2015-11-13", "values": regional_values},
            {"date": "2015-11-27", "values": regional_values},
        ]
        price_dates = [
            "2015-12-02", "2015-12-03", "2015-12-04",
            "2015-12-07", "2015-12-08", "2015-12-09",
        ]
        prices = [{"date": day, "value": 3.0 + index * 0.1} for index, day in enumerate(price_dates)]
        result = eia.build_forecast_window_audit(records, prices)
        self.assertEqual(result["revision_rows_before_five_region_start_excluded"], 0)
        self.assertEqual(result["holiday_or_special_schedule_weeks_excluded"], 1)
        self.assertEqual(result["complete_forecast_window_count"], 1)
        self.assertEqual(result["first_week_ending"], "2015-11-27")
        self.assertEqual(result["first_release_date"], "2015-12-03")
        self.assertEqual(result["target_last_session"], "2015-12-09")
        self.assertGreater(result["sample_rows"][0]["realized_variance"], 0)


    def test_forecast_window_audit_excludes_nymex_settlement_holiday_target_session(self):
        regional_values = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        records = [{"date": "2024-03-22", "values": regional_values}]
        price_dates = [
            "2024-03-27", "2024-03-28", "2024-03-29",
            "2024-04-01", "2024-04-02", "2024-04-03",
        ]
        prices = [{"date": day, "value": 2.0 + index * 0.1} for index, day in enumerate(price_dates)]
        with self.assertRaisesRegex(ValueError, "no complete five-session"):
            eia.build_forecast_window_audit(records, prices)


    def test_forecast_window_audit_labels_2018_sample_regime_break(self):
        regional_values = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        records = [
            {"date": "2018-08-10", "values": regional_values},
            {"date": "2018-09-07", "values": regional_values},
        ]
        price_dates = [
            "2018-08-15", "2018-08-16", "2018-08-17", "2018-08-20", "2018-08-21", "2018-08-22",
            "2018-09-12", "2018-09-13", "2018-09-14", "2018-09-17", "2018-09-18", "2018-09-19",
        ]
        prices = [{"date": day, "value": 2.0 + index * 0.01} for index, day in enumerate(price_dates)]
        result = eia.build_forecast_window_audit(records, prices)
        self.assertEqual(result["complete_forecast_window_count"], 2)
        self.assertEqual(result["sample_regime_counts"], {
            "2018_transition_2015_sample_first_release": 1,
            "2018_sample_first_release": 1,
        })



    def test_first_release_panel_uses_original_archive_values_and_labels_both_sample_transitions(self):
        def row(day, index, east):
            return {
                "date": day,
                "row_index": index,
                "source": "EIA-912",
                "explanation": "",
                "values": {
                    "east": east, "midwest": 200.0, "mountain": 50.0,
                    "pacific": 40.0, "south_central": 150.0,
                },
            }
        start = date(2015, 11, 6)
        end = date(2024, 11, 15)
        records = []
        cursor = start
        index = 0
        while cursor <= end:
            records.append(row(cursor.isoformat(), index + 1, 90.0 + index))
            cursor += eia.timedelta(days=7)
            index += 1
        panel = eia.build_first_release_panel(records)
        self.assertEqual(panel["summary"]["eligible_first_release_row_count"], 471)
        self.assertEqual(panel["records"][0]["values"]["east"], 91.0)
        regimes = panel["summary"]["sample_regime_counts"]
        self.assertEqual(regimes["2018_transition_2015_sample_first_release"], 8)
        self.assertEqual(regimes["2024_transition_2018_sample_first_release"], 8)
        self.assertEqual(regimes["2024_sample_first_release"], 1)
        self.assertEqual(sum(regimes.values()), 471)
        self.assertEqual(len(panel["summary"]["sha256"]), 64)

    def test_first_release_panel_fails_closed_on_duplicate_or_gapped_archive(self):
        regional = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        duplicate = [
            {"date": "2015-11-13", "row_index": 1, "source": "EIA-912", "explanation": "", "values": regional},
            {"date": "2015-11-13", "row_index": 2, "source": "EIA-912", "explanation": "", "values": regional},
        ]
        with self.assertRaisesRegex(ValueError, "unique and contiguous"):
            eia.build_first_release_panel(duplicate)
        gap = [
            {"date": "2015-11-13", "row_index": 1, "source": "EIA-912", "explanation": "", "values": regional},
            {"date": "2015-11-27", "row_index": 2, "source": "EIA-912", "explanation": "", "values": regional},
        ]
        with self.assertRaisesRegex(ValueError, "unique and contiguous"):
            eia.build_first_release_panel(gap)

    def test_spot_target_starts_after_release_and_uses_release_day_as_baseline(self):
        regional = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        records = [{"date": "2015-11-27", "values": regional}]
        dates = [
            "2015-12-03", "2015-12-04", "2015-12-07",
            "2015-12-08", "2015-12-09", "2015-12-10",
        ]
        prices = [{"date": day, "value": 3.0 + index * 0.1} for index, day in enumerate(dates)]
        result = eia.build_spot_forecast_window_audit(records, prices)
        self.assertEqual(result["complete_forecast_window_count"], 1)
        self.assertEqual(result["first_release_date"], "2015-12-03")
        self.assertEqual(result["target_first_session"], "2015-12-04")
        self.assertEqual(result["target_last_session"], "2015-12-10")
        self.assertEqual(result["target_return_count"], 5)
        self.assertFalse(result["target_assessment_time_verified"])
        self.assertEqual(result["target_vintage"], "CURRENT_VINTAGE_OUTCOME_ONLY")
        self.assertIn("weekday spot observations", result["target_definition"])
        self.assertNotIn("delivery-day", result["target_definition"])

    def test_spot_target_rejects_missing_release_baseline_or_incomplete_five_session_window(self):
        regional = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        records = [{"date": "2015-11-27", "values": regional}]
        incomplete = [
            {"date": "2015-12-04", "value": 3.1},
            {"date": "2015-12-07", "value": 3.2},
            {"date": "2015-12-08", "value": 3.3},
            {"date": "2015-12-09", "value": 3.4},
            {"date": "2015-12-10", "value": 3.5},
        ]
        with self.assertRaisesRegex(ValueError, "no complete five-session"):
            eia.build_spot_forecast_window_audit(records, incomplete)


    def test_eia_2023_release_delay_sources_and_calendar_overrides_are_explicit(self):
        self.assertIn("spot_price_methodology_pdf", eia.URLS)
        self.assertIn("eia_2023_release_delay_html", eia.URLS)
        self.assertIn(date(2023, 11, 9), eia.SPECIAL_EIA_SCHEDULE_DATES)
        self.assertIn(date(2023, 11, 16), eia.SPECIAL_EIA_SCHEDULE_DATES)
        self.assertEqual(eia.CO_RELEASED_WEEK_ENDINGS, {date(2023, 11, 3), date(2023, 11, 10)})
        self.assertEqual(eia.EIA_SPECIAL_RELEASE_EVENTS[0]["actual_release_date"], "2023-11-16")
        self.assertEqual(eia.EIA_SPECIAL_RELEASE_EVENTS[0]["source_url"], eia.URLS["eia_2023_release_delay_html"])

    def test_spot_window_audit_excludes_2023_delayed_co_release_and_adjacent_windows(self):
        regional = {
            "east": 100.0, "midwest": 200.0, "mountain": 50.0,
            "pacific": 40.0, "south_central": 150.0,
        }
        weeks = ["2023-10-20", "2023-10-27", "2023-11-03", "2023-11-10", "2023-11-17", "2023-11-24"]
        records = [{"date": week, "values": regional} for week in weeks]
        prices = []
        cursor = date(2023, 10, 26)
        last = date(2023, 12, 7)
        value = 3.0
        while cursor <= last:
            if cursor.weekday() < 5:
                prices.append({"date": cursor.isoformat(), "value": value})
                value += 0.01
            cursor += timedelta(days=1)
        result = eia.build_spot_forecast_window_audit(records, prices)
        self.assertEqual(result["complete_forecast_window_count"], 2)
        self.assertEqual(result["first_week_ending"], "2023-10-20")
        self.assertEqual(result["last_week_ending"], "2023-11-24")
        self.assertEqual(result["co_released_week_rows_excluded"], 2)
        self.assertEqual(result["special_schedule_weeks_excluded"], 1)

    def test_html_text_decodes_release_calendar_punctuation_entities(self):
        self.assertIn("November 8–10, 2023", eia.html_text(b"November 8&ndash;10, 2023"))

    def test_parse_date_text_accepts_iso_and_month_name_forms(self):
        self.assertEqual(eia.parse_date_text("2026-11-25"), "2026-11-25")
        self.assertEqual(eia.parse_date_text("November 25, 2026"), "2026-11-25")
        self.assertEqual(eia.parse_date_text("25-Nov-26"), "2026-11-25")
        self.assertIsNone(eia.parse_date_text("not a date"))

    def test_xls_summary_uses_pinned_parser_and_records_hash_and_date_range(self):
        class FakeSheet:
            name = "Historical Estimates"
            nrows = 3
            ncols = 3
            values = [
                ["Week Ending", "East", "Total"],
                ["2026-11-20", 919, 3858],
                ["2026-11-27", 910, 3810],
            ]
            def cell_value(self, row, col):
                return self.values[row][col]
            def cell_type(self, row, col):
                return 1 if isinstance(self.values[row][col], str) else 2

        class FakeBook:
            datemode = 0
            def sheets(self):
                return [FakeSheet()]
            def release_resources(self):
                pass

        class FakeXlrd:
            XL_CELL_DATE = 3
            @staticmethod
            def open_workbook(file_contents, on_demand):
                return FakeBook()

        with patch.object(eia, "xlrd", FakeXlrd):
            result = eia.summarize_xls(b"mock-xls-bytes", "history_xls")
        self.assertEqual(result["sheet_count"], 1)
        self.assertEqual(result["sheets"][0]["name"], "Historical Estimates")
        self.assertEqual(result["unique_date_count"], 2)
        self.assertEqual(result["first_detected_date"], "2026-11-20")
        self.assertEqual(result["last_detected_date"], "2026-11-27")
        self.assertEqual(len(result["sha256"]), 64)

    def test_xls_summary_fails_closed_when_dependency_missing(self):
        with patch.object(eia, "xlrd", None):
            with self.assertRaisesRegex(RuntimeError, "xlrd==2.0.2"):
                eia.summarize_xls(b"mock", "history_xls")

    def test_completed_nonacceptance_is_a_valid_source_screen_result(self):
        self.assertEqual(eia.execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(eia.execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


    def test_control_bridge_uses_exact_owner_command_and_fixed_target(self):
        root = Path(__file__).resolve().parents[1]
        bridge = (root / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        self.assertIn("github.event.comment.body == '/qfr-preflight-eia-ngs-regional-storage-source'", bridge)
        self.assertIn('/qfr-preflight-eia-ngs-regional-storage-source)', bridge)
        self.assertIn('workflow_id="eia-ngs-regional-storage-source-preflight.yml"', bridge)
        self.assertIn('elif [ "$workflow_id" = "cftc-weekly-swaps-source-preflight.yml" ]; then', bridge)
        self.assertIn('elif [ "$workflow_id" = "eia-ngs-regional-storage-source-preflight.yml" ]; then', bridge)
        self.assertIn("Equivalent CFTC Weekly Swaps source preflight already exists", bridge)
        self.assertIn("Equivalent EIA WNGSR source preflight already exists", bridge)
        self.assertIn('github.event.comment.user.login == \'takenthatusernameis-collab\'', bridge)
        self.assertIn('github.event.issue.number == 15', bridge)
        self.assertIn('source_sha:$source_sha', bridge)

    def test_target_workflow_is_exact_sha_read_only_preflight_with_separate_persistence(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github" / "workflows" / "eia-ngs-regional-storage-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotIn("\n  push:", workflow)
        self.assertIn("ref: ${{ inputs.source_sha }}", workflow)
        self.assertIn("cancel-in-progress: false", workflow)
        self.assertIn("timeout-minutes: 20", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("source_actor", workflow)



    def test_extract_weekly_records_finds_header_and_parses_dates(self):
        class FakeSheet:
            name = "original_data"
            values = [
                ["Revision archive note", "", "", ""],
                ["Week ending", "Source", "East Region", "Explanation"],
                ["2026-01-02", "EIA-912", 100.0, ""],
                ["2026-01-09", "EIA-912", 110.0, "Reclassification note"],
            ]
            nrows = len(values)
            ncols = len(values[0])
            def cell_value(self, row, col):
                return self.values[row][col]
            def cell_type(self, row, col):
                return 1 if isinstance(self.values[row][col], str) else 2

        class FakeBook:
            datemode = 0
            def sheets(self):
                return [FakeSheet()]
            def release_resources(self):
                pass

        class FakeXlrd:
            XL_CELL_DATE = 3
            @staticmethod
            def open_workbook(file_contents, on_demand):
                return FakeBook()

        with patch.object(eia, "xlrd", FakeXlrd):
            records = eia.extract_weekly_records(b"mock", "revision")
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["date"], "2026-01-02")
        self.assertEqual(records[1]["values"]["east"], 110.0)
        self.assertEqual(records[1]["explanation"], "Reclassification note")

    def test_vintage_audit_discloses_duplicate_dates_gaps_and_changed_values(self):
        history = [
            {"date": "2026-01-02", "row_index": 1, "source": "Current", "explanation": "", "values": {"east": 105.0}},
            {"date": "2026-01-09", "row_index": 2, "source": "Current", "explanation": "", "values": {"east": 115.0}},
            {"date": "2026-01-16", "row_index": 3, "source": "Current", "explanation": "", "values": {"east": 120.0}},
        ]
        revisions = [
            {"date": "2026-01-02", "row_index": 2, "source": "EIA-912", "explanation": "", "values": {"east": 100.0}},
            {"date": "2026-01-09", "row_index": 3, "source": "EIA-912", "explanation": "First note", "values": {"east": 110.0}},
            {"date": "2026-01-09", "row_index": 4, "source": "EIA-912", "explanation": "Second note", "values": {"east": 112.0}},
        ]
        audit = eia.audit_weekly_vintages(history, revisions)
        self.assertEqual(audit["revision_archive"]["unique_date_count"], 2)
        self.assertEqual(audit["revision_archive"]["duplicate_date_count"], 1)
        self.assertTrue(audit["revision_archive"]["dates_contiguous_weekly"])
        self.assertEqual(audit["history_dates_after_revision_archive_tail_count"], 1)
        self.assertEqual(audit["value_comparison"]["numeric_comparisons"], 3)
        self.assertEqual(audit["value_comparison"]["changed_values"], 3)
        self.assertEqual(audit["revision_archive"]["rows_with_explanation"], 2)


if __name__ == "__main__":
    unittest.main()
