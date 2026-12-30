"""v3.10.384 FSRS same-day Again freeze."""
import datetime, pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_repeated_again(self):
        today=datetime.date(2026,12,30)
        rec={"right":5,"wrong":0,"reps":5,"interval":60,"ease":2.5,"fsrs_stability":60.0,"fsrs_difficulty":5.0,"last_reviewed":"2026-12-01","due":"2027-01-30"}
        f.fsrs_update(rec,1,today)
        s,d=rec["fsrs_stability"],rec["fsrs_difficulty"]
        self.assertLess(s,60.0)
        for _ in range(4): f.fsrs_update(rec,1,today)
        self.assertEqual((rec["fsrs_stability"],rec["fsrs_difficulty"]),(s,d))
        self.assertEqual(rec["wrong"],5)
        self.assertIn("!sameDay || oldReps > 0 || oldInterval > 1",JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
