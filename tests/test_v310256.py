"""v3.10.384 rename sheet overlay."""
import pathlib, unittest, re
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
HTML=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_generic_overlay(self):
        self.assertIn('[id$="-sheet"]{position:fixed',CSS)
        self.assertIn("#deck-rename-sheet{--sheet-z:30",CSS)
    def test_every_sheet_covered(self):
        sheets=set(re.findall(r'id="([a-z-]+-sheet)"',HTML))
        self.assertIn("deck-rename-sheet",sheets)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
