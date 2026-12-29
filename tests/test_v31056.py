"""v3.10.74: stats entrance."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsAnimTests(unittest.TestCase):
    def test_entrance(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("--bar-scale", js)
        self.assertIn("@keyframes bar-grow", css)
        self.assertIn("@keyframes heat-in", css)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.100")
if __name__ == "__main__":
    unittest.main()
