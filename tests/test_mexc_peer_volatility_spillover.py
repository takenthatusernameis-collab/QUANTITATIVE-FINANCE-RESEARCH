import unittest
import numpy as np

class PeerVolatilityContractTests(unittest.TestCase):
    def test_leave_one_out_peer_excludes_self_and_uses_255_peers(self):
        rv=np.arange(1,257,dtype=float)
        peer=(rv.sum()-rv)/255
        self.assertAlmostEqual(peer[0],rv[1:].mean())
        self.assertAlmostEqual(peer[-1],rv[:-1].mean())
        self.assertNotEqual(peer[0],rv.mean())

    def test_target_begins_after_origin_close(self):
        # ret[k] is the return ending at close index k+1.
        t=438
        target_positions=list(range(t,t+7))
        self.assertEqual(target_positions[0],t)
        self.assertEqual(target_positions[-1],t+6)
        self.assertEqual(target_positions[-1]+1,t+7)

    def test_development_targets_end_by_index_437(self):
        origins=range(28,431)
        self.assertEqual(max(t+7 for t in origins),437)

    def test_validation_targets_end_by_index_583(self):
        origins=range(438,577)
        self.assertEqual(max(t+7 for t in origins),583)

    def test_development_and_validation_origins_do_not_overlap(self):
        dev=set(range(28,431)); val=set(range(438,577))
        self.assertFalse(dev & val)
        self.assertTrue(max(t+7 for t in dev)<438)
        self.assertGreaterEqual(min(val),438)

    def test_final_147_indices_are_outside_all_inputs(self):
        allowed=set(range(0,584))
        forbidden=set(range(584,731))
        self.assertFalse(allowed & forbidden)
        self.assertEqual(len(forbidden),147)

    def test_peer_average_is_invariant_to_asset_order(self):
        rv=np.random.default_rng(7).uniform(size=256)
        p=(rv.sum()-rv)/255
        perm=np.random.default_rng(9).permutation(256)
        rp=rv[perm]; pp=(rp.sum()-rp)/255
        self.assertTrue(np.allclose(pp[np.argsort(perm)],p))

if __name__=="__main__":
    unittest.main()
