"""v3.10.384: mcBuildableCards lazy pair counts."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McBuildableTests(unittest.TestCase):
    def test_lazy_pair(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("byIdA", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
