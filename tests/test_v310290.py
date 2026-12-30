"""v3.10.384 optimizer cap."""
import time, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_cap(self):
        records={str(i):{"fsrs_log":[[10,3,20.0]]*50} for i in range(2000)}
        start=time.time(); result=f.fsrs_optimize(records)
        self.assertLess(time.time()-start,5.0)
        self.assertEqual(result["total_samples"],100000)
        self.assertLessEqual(result["samples"],20000)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
