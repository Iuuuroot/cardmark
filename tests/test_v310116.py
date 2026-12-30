"""v3.10.384: FSRS-4.5 initial difficulty / mean reversion.

D0(G) = w4 - (G-3)*w5 (first Good = w4 = 5.1618) and the
difficulty update mean-reverts to D0(3).  The old (grade-1)
form put every new card 2.46 too easy; measured Good-only
intervals ran 4/20/83/302/971d instead of 4/15/49/146/393d.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
DAY = date(2026, 12, 30)
class FsrsDifficultyTests(unittest.TestCase):
    def test_init_difficulty(self):
        got = [round(f._fsrs_init_difficulty(g), 4)
               for g in (1, 2, 3, 4)]
        self.assertEqual(got, [7.6214, 6.3916, 5.1618, 3.932])
    def test_good_sequence(self):
        card = f.Card(question="q", answer="a")
        rec, day, seq = f._blank_record(card), DAY, []
        for _ in range(5):
            rec = f.fsrs_update(rec, 3, day)
            seq.append(rec["interval"])
            day = date.fromisoformat(rec["due"])
        self.assertEqual(seq, [4, 15, 49, 146, 393])
        self.assertAlmostEqual(rec["fsrs_difficulty"], 5.1618,
                               places=3)
    def test_easy_hard_again_sequences(self):
        card = f.Card(question="q", answer="a")
        for grade, want in ((4, [14, 141, 1169]),
                            (2, [1, 2, 3]), (1, [1, 1, 1])):
            rec, day, seq = f._blank_record(card), DAY, []
            for _ in range(3):
                rec = f.fsrs_update(rec, grade, day)
                seq.append(rec["interval"])
                day = date.fromisoformat(rec["due"])
            self.assertEqual(seq, want, grade)
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("(g - 3) * FSRS_WEIGHTS[5]", js)
        self.assertIn("w[7] * fsrsInitD(3)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
