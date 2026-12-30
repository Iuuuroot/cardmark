"""v3.10.384: cross-tab merge structural equality."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SameJsonTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("Structural equality for JSON-shaped", js)
        self.assertNotIn(
            "JSON.stringify(a ?? null) === JSON.stringify(b ?? null)",
            js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
