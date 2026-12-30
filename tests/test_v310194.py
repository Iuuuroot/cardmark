"""v3.10.276: merge base heal memoised."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BaseHealCacheTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("baseHealCache", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.276")
if __name__ == "__main__":
    unittest.main()
