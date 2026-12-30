"""v3.10.90: split sheet fields show placeholders."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SplitPlaceholderTests(unittest.TestCase):
    def test_i18n_and_wiring(self):
        app = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('splitNamePh: "新牌組名稱"', app)
        self.assertIn('splitTextPh: "Paste your notes…"', app)
        self.assertIn('setPlaceholder($("split-name"), t("splitNamePh"))', app)
        self.assertIn('setPlaceholder($("split-text"), t("splitTextPh"))', app)
        html = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        self.assertIn('data-i18n-aria="splitNamePh"', html)
        self.assertIn('data-i18n-aria="splitTextPh"', html)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("split-placeholder-geometry", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
