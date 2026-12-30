"""v3.10.88: filter chips compact on narrow screens."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ChipTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".browser-sort .pill,.sep-chip{min-height:44px;", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("chip-geometry", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
