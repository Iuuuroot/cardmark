"""v3.10.75: long-content squeeze fixes (320px/en/night/
21px): deck-list + palette label 150px floor with wrap,
browser meta two-line clamp, tags textarea."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SqueezeTests(unittest.TestCase):
    def test_css_floors(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        for frag in (".deck-item{flex-wrap:wrap}",
                     ".deck-item-main{flex:1 1 150px}",
                     ".deck-item-star{margin-left:auto}",
                     ".palette-item{flex-wrap:wrap}",
                     ".palette-label{flex:1 1 150px}",
                     ".palette-hint{margin-left:auto}",
                     ".browser-meta{display:-webkit-box;"
                     "-webkit-line-clamp:2",
                     "#f-tags{height:calc(3.1em"):
            self.assertIn(frag, css)

    def test_tags_textarea(self):
        html = (ROOT / "mobile/index.html").read_text(
            encoding="utf-8")
        self.assertIn('<textarea id="f-tags" rows="2"', html)
        self.assertNotIn('<input id="f-tags"', html)
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        # parser splits on any whitespace incl. newline
        # (v3.10.443: shared parseTagInput, full-width too)
        self.assertIn('parseTagInput($("f-tags").value)', js)

    def test_audit_guards(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("deck-list-geometry", audit)
        self.assertIn("palette-label-geometry", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
