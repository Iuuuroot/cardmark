"""v3.10.384 match focus/TTS/kb css."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_fixes(self):
        self.assertIn('el.setAttribute("aria-disabled", "true")',JS)
        self.assertNotIn("el.disabled = true;\n        }\n      }\n      haptic",JS)
        self.assertIn("speechSynthesis.cancel()",JS)
        self.assertNotIn("\n#deck-sheet.show .sheet-card,",CSS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
