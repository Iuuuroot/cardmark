"""v3.10.384: CSV formula-escape apostrophe parity.

Desktop escapes any run of leading apostrophes before a
formula (''=SUM -> '''=SUM) and unescapes one level.
Mobile only looked one apostrophe deep: ''=SUM exported
bare, and desktop's export re-imported on the phone with
an extra '. Mobile now mirrors desktop both ways.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CsvEscapeTests(unittest.TestCase):
    def test_desktop_reference(self):
        for s in ["=SUM(A1)", "'=SUM(A1)", "''=SUM(A1)", "-5"]:
            self.assertEqual(f._csv_unescape_cell(f._csv_escape_cell(s)), s)
        self.assertEqual(f._csv_escape_cell("''=SUM(A1)"), "'''=SUM(A1)")
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("isFormulaCell(text.replace(/^'+/, \"\"))", js)
        self.assertIn("text.slice(1).replace(/^'+/, \"\")", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
