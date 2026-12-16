import unittest
import numpy as np
from tree_engine import analyze, georeference_candidates

class TreeEngineTests(unittest.TestCase):
    def test_empty_coverage(self):
        r=analyze([[np.nan]],[[True]],1,2,1)
        self.assertIsNone(r["candidate_count"])
    def test_candidate_not_inventory(self):
        r=analyze([[0,0,0],[0,5,0],[0,0,0]],np.ones((3,3),bool),1,2,1)
        self.assertEqual(r["candidate_count"],1)
        p=georeference_candidates(r["candidates"],[2,0,100,0,-2,200],"EPSG:32617")[0]
        self.assertEqual((p["x"],p["y"],p["classification"]),(103,197,"candidate"))
    def test_invalid_transform(self):
        with self.assertRaises(ValueError):
            georeference_candidates([], [0,0,0,0,0,0],"EPSG:32617")
if __name__=="__main__": unittest.main()
