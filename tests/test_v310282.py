"""v3.10.384 mobile assessment guard + split sheet close."""
import pathlib, re, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
HTML=(ROOT/"mobile/index.html").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_guards(self):
        for fn in ("function switchDeck(i) {\n    if (assessmentBlocked())",
                   "function practiceFolder(folder) {\n    if (assessmentBlocked())"):
            self.assertIn(fn,JS)
        self.assertIn('"split-open", "folders-open"',JS)
        self.assertEqual(JS.count('["split-sheet", () => hideSheet("split-sheet")]'),2)
    def test_every_sheet_esc_closable(self):
        sheets=set(re.findall(r'id="([a-z-]+-sheet)"',HTML))
        missing=[s for s in sheets if f'["{s}"' not in JS]
        self.assertEqual(missing,[])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
