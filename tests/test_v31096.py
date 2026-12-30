"""v3.10.109: edit textarea heights are exact line counts."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class TextareaTests(unittest.TestCase):
    def test_exact_line_heights(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("textarea half-line audit", css)
        self.assertIn("#f-q,#f-a{height:calc(4.65em + 18px)}", css)
        self.assertIn("#f-hint{height:calc(3.1em + 18px)}", css)
        self.assertIn("#f-tags{height:calc(3.1em + 18px)}", css)
        self.assertIn("#folder-edit-name{height:calc(3.1em + 18px)}", css)
        self.assertIn("padding-bottom:4px}", css)
        self.assertNotIn("height:calc(5.4em", css)
        self.assertNotIn("height:calc(3.6em", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("textarea-geometry", audit)
        self.assertIn("TEXTAREA HALF LINE", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
