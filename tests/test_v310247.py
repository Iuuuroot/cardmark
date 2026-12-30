"""v3.10.249: mcBuildableCards lazy pair counts."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McBuildableTests(unittest.TestCase):
    def test_lazy_pair(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("const needsPair = list.some", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.249")
if __name__ == "__main__":
    unittest.main()
