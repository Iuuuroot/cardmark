"""v3.10.276: mobile CSV export UI + BOM parity."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CsvTests(unittest.TestCase):
    def test_ui_and_bom(self):
        html=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('id="export-csv"',html)
        self.assertIn("exportCardsCsv(state.cards)",js)
        self.assertIn('"\\ufeff" + rows.map',js)
    def test_desktop_bom(self):
        card=f.Card(question="q",answer="a")
        self.assertTrue(f.export_cards([card],"csv").startswith("\ufeff"))
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
