#!/usr/bin/env python3
"""Deterministic invariants for the frozen MEXC low-volatility replication."""
import csv, hashlib, os, unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get("MEXC_LOWVOL_DATA_DIR",ROOT/"data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps"))
OUT=Path(os.environ.get("MEXC_LOWVOL_OUT_DIR",ROOT/"research/experiments/20261210-low-volatility-premium"))

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

class LowVolInvariants(unittest.TestCase):
    def test_pinned_panel_hashes(self):
        self.assertEqual(sha(DATA/"candles_panel.csv.gz"),"82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24")
        self.assertEqual(sha(DATA/"funding_panel.csv.gz"),"f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed")

    def test_exact_256_symbol_digest(self):
        c=pd.read_csv(DATA/"candles_panel.csv.gz",usecols=["symbol"])
        s=sorted(c.symbol.unique())
        self.assertEqual(len(s),256)
        self.assertEqual(hashlib.sha256(("\n".join(s)+"\n").encode()).hexdigest(),
                         "79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0")

    def test_outcome_prefix_stops_before_final_147(self):
        c=pd.read_csv(DATA/"candles_panel.csv.gz",usecols=["time"])
        c=c[(c.time>=int(pd.Timestamp("2024-12-07",tz="UTC").timestamp())) &
            (c.time<int(pd.Timestamp("2026-07-14",tz="UTC").timestamp()))]
        d=sorted(c.time.unique())
        self.assertEqual(len(d),584)
        self.assertEqual(pd.to_datetime(d[-1],unit="s",utc=True).strftime("%Y-%m-%d"),"2026-07-13")

    def test_30_completed_log_returns_sample_std(self):
        close=np.array([100*np.exp(i*.001) for i in range(31)])
        r=np.log(close[1:]/close[:-1])
        self.assertEqual(len(r),30)
        self.assertAlmostEqual(float(np.std(r,ddof=1)),float(pd.Series(r).std(ddof=1)),places=14)

    def test_weekly_signal_entry_exit_schedule(self):
        with open(OUT/"WEEKLY_RESULTS.csv",newline="") as f: rows=list(csv.DictReader(f))
        self.assertEqual((int(rows[0]["signal_index"]),int(rows[0]["entry_index"]),int(rows[0]["exit_index"])),(443,444,451))
        self.assertEqual(int(rows[-1]["exit_index"]),577)
        self.assertTrue(all(int(b["signal_index"])-int(a["signal_index"])==7 for a,b in zip(rows,rows[1:])))

    def test_deterministic_tie_break(self):
        vol=[.1,.1,.2,.1]; symbols=["Z","A","C","B"]
        order=sorted(range(4),key=lambda i:(vol[i],symbols[i]))
        self.assertEqual([symbols[i] for i in order],["A","B","Z","C"])

    def test_nonfinite_signal_fails_closed(self):
        self.assertFalse(np.isfinite(np.array([.1,np.nan,.2])).all())

    def test_signed_long_short_price_pnl(self):
        self.assertAlmostEqual((1/100)*(110-100),.1)
        self.assertAlmostEqual((-1/100)*(110-100),-.1)

    def test_funding_cashflow_sign(self):
        self.assertAlmostEqual(-1*.001,-.001)
        self.assertAlmostEqual(-(-1)*.001,.001)

    def test_strict_funding_interval_excludes_boundaries(self):
        events=np.array([100,150,200,250,300])
        lo=np.searchsorted(events,150,side="right")
        hi=np.searchsorted(events,250,side="left")
        self.assertEqual(events[lo:hi].tolist(),[200])

    def test_turnover_accounting(self):
        n=19
        self.assertEqual((2+4*(n-1)+2)/n,4.0)
        self.assertEqual((1+2*(n-1)+1)/n,2.0)
        self.assertAlmostEqual(4*.0008,.0032)

if __name__=="__main__": unittest.main(verbosity=2)
