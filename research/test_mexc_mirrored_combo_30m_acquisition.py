import csv, gzip, json, pathlib, tempfile, unittest
from mexc_mirrored_combo_30m_acquisition import merge_ranges, parse_rows, read_signals, write_gzip_csv

class AcquisitionTests(unittest.TestCase):
    def test_merge_ranges_respects_2000_row_limit(self):
        day = 86400
        ranges = merge_ranges({0, 40*day, 81*day})
        self.assertEqual(ranges, [(0, 40*day+day), (81*day, 82*day)])
        self.assertLessEqual((ranges[0][1]-ranges[0][0])//1800+1, 2000)

    def test_daily_selection_uses_exact_adjacent_24h_closes(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)/"daily.csv.gz"
            rows = [
                {"symbol":"A_USDT","time":0,"open":10,"high":10,"low":10,"close":10},
                {"symbol":"A_USDT","time":86400,"open":10,"high":12,"low":10,"close":12},
                {"symbol":"B_USDT","time":0,"open":10,"high":10,"low":10,"close":10},
                {"symbol":"B_USDT","time":86400,"open":10,"high":9,"low":8,"close":8},
                {"symbol":"C_USDT","time":86400,"open":10,"high":20,"low":10,"close":20},
            ]
            write_gzip_csv(p,["symbol","time","open","high","low","close"],rows)
            signals, selected, n = read_signals(p,86400,3*86400)
            self.assertEqual(n,3)
            self.assertEqual(len(signals),1)
            self.assertEqual(signals[0]["gainer_symbol"],"A_USDT")
            self.assertEqual(signals[0]["loser_symbol"],"B_USDT")
            self.assertEqual(signals[0]["execution_day"],2*86400)
            self.assertNotIn("C_USDT",selected)

    def test_daily_selection_accepts_canonical_eight_column_panel(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)/"daily.csv.gz"
            rows = [
                {"symbol":"A_USDT","time":0,"open":10,"high":10,"low":10,"close":10,"vol":1,"amount":10},
                {"symbol":"A_USDT","time":86400,"open":10,"high":12,"low":10,"close":12,"vol":2,"amount":24},
                {"symbol":"B_USDT","time":0,"open":10,"high":10,"low":10,"close":10,"vol":1,"amount":10},
                {"symbol":"B_USDT","time":86400,"open":10,"high":9,"low":8,"close":8,"vol":2,"amount":16},
            ]
            columns = ["symbol","time","open","high","low","close","vol","amount"]
            write_gzip_csv(p, columns, rows)
            signals, selected, n = read_signals(p,86400,3*86400)
            self.assertEqual(n,2)
            self.assertEqual(len(signals),1)
            self.assertEqual(signals[0]["gainer_symbol"],"A_USDT")
            self.assertEqual(signals[0]["loser_symbol"],"B_USDT")
            self.assertEqual(set(selected),{"A_USDT","B_USDT"})
    def test_parse_rows_checks_30m_cadence_and_ohlc(self):
        payload={"success":True,"code":0,"data":{"time":[1800,3600],"open":[10,11],"high":[12,12],"low":[9,10],"close":[11,11],"vol":[3,4],"amount":[33,44]}}
        rows=parse_rows(payload,"A_USDT",1800,3600)
        self.assertEqual([r["time"] for r in rows],[1800,3600])
        payload["data"]["time"]=[1800,3601]
        with self.assertRaises(ValueError): parse_rows(payload,"A_USDT",1800,3601)

    def test_parse_rows_rejects_misaligned_arrays(self):
        payload={"success":True,"code":0,"data":{"time":[1800],"open":[10],"high":[12],"low":[9],"close":[11,12],"vol":[3]}}
        with self.assertRaises(ValueError): parse_rows(payload,"A_USDT",1800,1800)

    def test_gzip_csv_has_deterministic_content(self):
        with tempfile.TemporaryDirectory() as td:
            a,b=pathlib.Path(td)/"a.gz",pathlib.Path(td)/"b.gz"
            rows=[{"symbol":"A_USDT","time":1800}]
            write_gzip_csv(a,["symbol","time"],rows); write_gzip_csv(b,["symbol","time"],rows)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with gzip.open(a,"rt",encoding="utf-8") as f:
                self.assertEqual(list(csv.DictReader(f)),[{"symbol":"A_USDT","time":"1800"}])

if __name__=="__main__": unittest.main()
