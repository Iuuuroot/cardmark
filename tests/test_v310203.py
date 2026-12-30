"""v3.10.384: haptics row aria guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class HapticsRowTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        seg = js[js.index("function refreshHapticsRow"):js.index("function makeEmptyState")]
        self.assertIn('setAttr(row, "aria-checked"', seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
