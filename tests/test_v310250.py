"""v3.10.250: mobile deck rename."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RenameTests(unittest.TestCase):
    def test_ui_and_helper(self):
        html=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('id="rename-deck"',html)
        self.assertIn('id="deck-rename-sheet"',html)
        self.assertIn("function renameDeck",js)
        self.assertIn("deckNameDuplicate",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
