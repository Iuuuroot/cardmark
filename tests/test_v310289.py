"""v3.10.384 fsrs_log clean fast path."""
import time, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_fast_and_copy(self):
        rec={"right":5,"wrong":1,"reps":5,"interval":60,"ease":2.5,
             "fsrs_stability":60.0,"fsrs_difficulty":5.0,
             "fsrs_log":[[10,3,50.0]]*50,
             "last_reviewed":"2026-12-01","due":"2027-01-30"}
        stats={str(i):dict(rec,fsrs_log=[list(e) for e in rec["fsrs_log"]])
               for i in range(2000)}
        f._clean_stats(stats)
        start=time.time(); out=f._clean_stats(stats)
        self.assertLess(time.time()-start,1.0)
        out["0"]["fsrs_log"][0][0]=999
        self.assertEqual(stats["0"]["fsrs_log"][0][0],10)
        again=f._clean_stats(stats)
        self.assertEqual(again["0"]["fsrs_log"][0][0],10)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
