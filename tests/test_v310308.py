"""v3.10.383 optimizer bounded."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_cap(self):
        records={str(i):{"fsrs_log":[[10,3,20.0]]*50} for i in range(2000)}
        r=f.fsrs_optimize(records)
        self.assertEqual(r["total_samples"],100000)
        self.assertLessEqual(r["samples"],20000)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
