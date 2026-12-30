"""v3.10.384: skip/undo travel like a grade.

Skip ("next") hard-cut via render() and undoGrade hard-cut
back, while grading exits 200ms and springs in 420ms — one
study flow, three feels. Skip now runs transitionAdvance
with the same busy/token guards as grade(); undo enters
from the left (direction -1), the way back.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SkipUndoTravelTests(unittest.TestCase):
    def test_mobile(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function animateNextCardIn(direction)", js)
        self.assertIn("direction === -1 ? -28 : 28", js)
        self.assertIn("animateNextCardIn(-1)", js)
        # skip commits inside transitionAdvance, guarded
        i = js.index('const token = sessionToken, skipId')
        seg = js[i:i + 900]
        self.assertIn("transitionAdvance(() => {", seg)
        self.assertIn("gradeAdvanceBusy = false", seg)
        self.assertIn("animateNextCardIn();", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
