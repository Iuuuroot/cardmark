"""v3.10.109: short-landscape home uses width, not height."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class LandscapeHomeTests(unittest.TestCase):
    def test_landscape_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("landscape home audit", css)
        self.assertIn("@media (orientation:landscape) and (max-height:500px)", css)
        self.assertIn(".dashboard{grid-template-columns:repeat(4,minmax(0,1fr))", css)
        self.assertIn(".today-start{flex:0 0 auto}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("landscape-geometry", audit)
        self.assertIn("LANDSCAPE HOME TALL", audit)
        self.assertIn("[844,390,false]", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
