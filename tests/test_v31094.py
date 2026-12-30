"""v3.10.94: mode-sheet banner text column reclaimed at 320px."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BannerTests(unittest.TestCase):
    def test_very_narrow_banner(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("banner squeeze audit", css)
        self.assertIn(".starred-banner{padding-inline:14px;gap:8px}", css)
        self.assertIn(".starred-banner-star .svg-icon{width:22px;height:22px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("banner-geometry", audit)
        self.assertIn("BANNER TEXT SQUEEZED", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
