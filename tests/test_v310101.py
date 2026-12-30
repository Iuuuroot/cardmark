"""v3.10.109: tablet body-width cap restored."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class TabletBodyCapTests(unittest.TestCase):
    def test_cap_not_defeated(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("body{margin:0 auto;max-width:560px", css)
        self.assertNotIn("html,body{max-width:100%}", css)
        self.assertIn("tablet audit (768x1024", css)
    def test_landscape_keeps_full_width(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("tablet audit (768x1024"):]
        self.assertIn("orientation:landscape", tail)
        self.assertIn("body{max-width:100%}", tail)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("[768,1024,false]", audit)
        self.assertIn("BODY CAP DEFEATED", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
