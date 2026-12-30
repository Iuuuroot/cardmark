"""v3.10.80: forecast labels alternate on narrow, home
deck name two-line clamp, folder-edit name textarea."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class StatsHomeTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        for frag in (
            ".stats-forecast .week-col:nth-child(even) "
            ".week-day{\n    visibility:hidden}",
            "#deck-name{white-space:normal;"
            "display:-webkit-box;\n  -webkit-line-clamp:2",
            "#folder-edit-name{height:calc(3.1em"):
            self.assertIn(frag, css)

    def test_folder_edit_textarea(self):
        html = (ROOT / "mobile/index.html").read_text(
            encoding="utf-8")
        self.assertIn(
            '<textarea id="folder-edit-name" rows="2"', html)
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn('.replace(/\\s+/g, " ").trim()', js)

    def test_audit_guards(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("forecast-geometry", audit)
        self.assertIn("home-deck-geometry", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
