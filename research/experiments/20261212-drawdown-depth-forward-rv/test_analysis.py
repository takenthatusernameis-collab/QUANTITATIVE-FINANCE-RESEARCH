import unittest

def consecutive_window(timestamps, i, back=27, forward=5):
    lo=i-back
    hi=i+forward
    return (lo>=0 and hi<len(timestamps)
            and all(timestamps[j]-timestamps[j-1]==86400 for j in range(lo+1,hi+1)))

class GapSafetyTests(unittest.TestCase):
    def test_contiguous_window_passes(self):
        ts=[1609459200+i*86400 for i in range(40)]
        self.assertTrue(consecutive_window(ts,28))
    def test_internal_gap_fails(self):
        ts=[1609459200+i*86400 for i in range(40)]
        ts[20]+=3600
        self.assertFalse(consecutive_window(ts,28))
    def test_leading_gap_fails(self):
        ts=[1609459200+i*86400 for i in range(40)]
        ts[0]+=86400
        self.assertFalse(consecutive_window(ts,28))

if __name__=="__main__": unittest.main()
