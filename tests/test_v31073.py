"""v3.10.74: FSRS optimize pill wraps its long English
label (global .pill nowrap overflowed the pill at
320px); palette hints stay on one line."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SqueezeTests(unittest.TestCase):
    def test_fsrs_wrap(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn("#fsrs-optimize{white-space:normal;"
                      "overflow-wrap:anywhere;", css)

    def test_palette_hint_nowrap(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(".palette-hint{white-space:nowrap;"
                      "max-width:none}", css)

    def test_audit_guards(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("fsrs-geometry", audit)
        self.assertIn("palette-hint-geometry", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
