"""v3.10.109: learned UI principles (native, zero deps)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class LearnedUiTests(unittest.TestCase):
    def test_principles(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.109 learned"):]
        self.assertIn("--motion-open:250ms", tail)
        self.assertIn("--motion-close:160ms", tail)
        self.assertIn("feTurbulence", tail)
        self.assertIn("pointer-events:none", tail)
        self.assertIn("inset 0 1px 0 var(--surface-highlight)", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
        self.assertIn("forced-colors:active", tail)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("learned-ui-geometry", audit)
        self.assertIn("LEARNED UI PRINCIPLES LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
