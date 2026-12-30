"""v3.10.384: numeric healing shapes match desktop int().

JS Number() accepted "1e3"/"0x10"/[5] as real counts while
desktop int() heals them to 0 — a junk backup count could
outrank real progress in a phone merge. safeNum now accepts
only numbers/booleans/plain integer strings; safeEase rejects
arrays/objects; cleanStats/cleanDaily reject array shapes;
junk due objects heal to null, never "[object Object]".
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class HealingShapeTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f._safe_int("1e3"), 0)
        self.assertEqual(f._safe_int("0x10"), 0)
        self.assertEqual(f._clean_stats([{"right": 3}]), {})
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn(r"/^[+-]?\d[\d_]*$/", js)
        self.assertIn("Array.isArray(raw)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
