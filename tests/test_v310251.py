"""v3.10.251: mobile deck delete with confirm, progress kept."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeleteTests(unittest.TestCase):
    def test_ui_and_helper(self):
        html=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('id="delete-deck"',html)
        self.assertIn("function deleteDeck",js)
        self.assertIn("deleteDeckConfirm",js)
        self.assertIn("deleteDeckLast",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
