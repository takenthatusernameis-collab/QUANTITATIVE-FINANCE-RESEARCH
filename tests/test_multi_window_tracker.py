#!/usr/bin/env python3
"""Deterministic edge-contract tests for the multi-window tracker."""
import sys
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research/experiments/20261216-multi-window-extreme-gainer-loser-tracker"))
import build_tracker as tracker
import finalize_tracker as finalizer

class TrackerContractTests(unittest.TestCase):
    def test_all_formation_window_boundaries_and_daily_gaps(self):
        for lookback in tracker.FORMATION_WINDOWS:
            with self.subTest(lookback=lookback):
                present=np.ones((lookback+2,1),dtype=bool)
                prefix=np.vstack([np.zeros((1,1),dtype=np.int32),
                                  np.cumsum(~present,axis=0,dtype=np.int32)])
                self.assertTrue(bool(tracker.complete_window_mask(prefix,lookback,lookback)[0]))
                present[1,0]=False
                prefix=np.vstack([np.zeros((1,1),dtype=np.int32),
                                  np.cumsum(~present,axis=0,dtype=np.int32)])
                self.assertFalse(bool(tracker.complete_window_mask(prefix,lookback,lookback)[0]))

    def test_explicit_asset_class_labels_without_ticker_inference(self):
        self.assertEqual(tracker.classify_asset_class("equity", "stock"), "equity")
        self.assertEqual(tracker.classify_asset_class("unknown label"), "unclassified")

    def test_insufficient_breadth_boundary(self):
        self.assertFalse(tracker.has_minimum_breadth(19))
        self.assertTrue(tracker.has_minimum_breadth(20))

    def test_symbol_ascending_ties_for_both_extremes(self):
        symbols=np.asarray(["A","B","C","D"],dtype=object)
        indices=np.arange(4,dtype=np.int64)
        winner,loser,top_ties,bottom_ties=tracker.select_extremes(
            symbols,indices,np.asarray([0.2,0.2,-0.1,-0.1]))
        self.assertEqual((winner,loser,top_ties,bottom_ties),(0,2,2,2))
        self.assertEqual(symbols[winner],"A")
        self.assertEqual(symbols[loser],"C")

    def test_all_forward_horizon_endpoints_and_no_lookahead(self):
        for horizon in tracker.FORWARD_HORIZONS:
            with self.subTest(horizon=horizon):
                observed=np.arange(horizon+2,dtype=np.int64)
                opens=np.arange(horizon+2,dtype=float)+10.0
                outcome=tracker.next_open_outcome(opens,observed,0,horizon)
                self.assertIsNotNone(outcome)
                value,entry,exit_=outcome
                self.assertEqual(entry,1)
                self.assertEqual(exit_,horizon+1)
                self.assertAlmostEqual(value,opens[horizon+1]/opens[1]-1.0)
                self.assertGreater(entry,0)
                self.assertIsNone(tracker.next_open_outcome(opens,observed[:-2],0,horizon))

    def test_ragged_observations_and_invalid_prices_are_missing(self):
        observed=np.asarray([0,2,5,8],dtype=np.int64)
        opens=np.asarray([10.0,11.0,12.0,13.0,14.0,15.0,16.0,17.0,18.0])
        outcome=tracker.next_open_outcome(opens,observed,0,1)
        self.assertEqual(outcome[1:],(2,5))
        opens[2]=0.0
        self.assertIsNone(tracker.next_open_outcome(opens,observed,0,1))
        opens[2]=float("nan")
        self.assertIsNone(tracker.next_open_outcome(opens,observed,0,1))

    def test_gzip_output_is_deterministic_and_round_trips(self):
        payload=b"signal_date,symbol,return\\n2026-01-01,ABC,0.1\\n"
        first=finalizer.compress_deterministically(payload)
        second=finalizer.compress_deterministically(payload)
        self.assertEqual(first,second)
        self.assertEqual(__import__("gzip").decompress(first),payload)

    def test_extreme_selection_rejects_empty_or_misaligned_inputs(self):
        with self.assertRaises(ValueError):
            tracker.select_extremes(["A"],np.asarray([],dtype=int),np.asarray([],dtype=float))
        with self.assertRaises(ValueError):
            tracker.select_extremes(["A","B"],np.asarray([0,1]),np.asarray([0.1]))

if __name__=="__main__":
    unittest.main()
