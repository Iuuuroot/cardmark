"""v3.10.384 mobile Anki export parity."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
HTML=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_wiring(self):
        self.assertIn("function exportCardsAnki(cards)",JS)
        self.assertIn('id="export-anki"',HTML)
        self.assertIn('"export-anki"',JS)
    def test_desktop_reference(self):
        cards=[f.Card(question="'=formula",answer="Paris",tags=[])]
        self.assertEqual(f.export_cards(cards,"anki"),
                         "#separator:tab\n#html:true\n&#39;=formula\tParis\t\n")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
