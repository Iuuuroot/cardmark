"""v3.10.74: card edit Q/A/hint are textareas (long
text in single-line inputs was mostly invisible while
editing); tags joined them in v3.10.75."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class TextareaTests(unittest.TestCase):
    def test_fields(self):
        html = (ROOT / "mobile/index.html").read_text(
            encoding="utf-8")
        self.assertIn(
            '<textarea id="f-q" rows="3" data-autofocus',
            html)
        self.assertIn('<textarea id="f-a" rows="3"', html)
        self.assertIn('<textarea id="f-hint" rows="2"',
                      html)
        self.assertIn('<textarea id="f-tags" rows="2"',
                      html)

    def test_style(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(".sheet-card textarea{", css)
        self.assertIn("resize:none;overflow-y:auto;"
                      "max-height:180px;", css)
        self.assertIn(
            "#f-q,#f-a{height:calc(4.65em", css)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
