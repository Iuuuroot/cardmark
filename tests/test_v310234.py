"""v3.10.384: exam filters unbuildable cards; no dead reveal."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ExamBuildableTests(unittest.TestCase):
    def test_exam_filters_and_hint_counts_buildable(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("cards = mcBuildableCards(cards, state.cards);", js)
        self.assertIn("examAvailable = mcBuildableCards(examPool, state.cards).length;", js)
        self.assertIn('practiceKind === "mc" || practiceKind === "exam"', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
