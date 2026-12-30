"""v3.10.384: score/percent rounding parity.

Desktop exam/test scores, daily-goal percent, blocks
points, mastery percent and the FSRS retention entry used
Python round() (banker's rounding) while mobile uses
Math.round (half-up): exam 1/8 read 12 on desktop and 13
on the phone, 5/8 read 62 vs 63, 1/40 read 2 vs 3.  All
user-visible score/percent sites now use _round_half_up,
like scheduling intervals (v3.10.121) and plan percent
(v3.10.123); internal float rounding (ease, stability
storage) is unchanged.  Score parity fuzzed over every
correct/total up to 200: 0/20,300 mismatches.  Gemini
flash-lite concurred; all sites are non-negative, so
floor(x+0.5) matches Math.round exactly.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ScoreRoundingTests(unittest.TestCase):
    def test_exam_score_half_up(self):
        cards = [f.Card(question=f"q{i}", answer=f"a{i}")
                 for i in range(8)]
        s = f.ExamSession(cards, minutes=10)
        s.answer(cards[0], True)
        for c in cards[1:]:
            s.answer(c, False)
        self.assertEqual(s.report()["score"], 13)
    def test_no_bankers_score_sites(self):
        src = (ROOT / "flashdrill.py").read_text(
            encoding="utf-8")
        self.assertNotIn('"score": round(', src)
        self.assertNotIn("percent = (round(", src)
        app = (ROOT / "flashdrill_app.py").read_text(
            encoding="utf-8")
        self.assertNotIn("percent=round(", app)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
