"""v3.10.665 perf/OCR freeze."""
import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V665(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.665"):]
        self.assertIn("pointer-events:none!important",tail)
        self.assertIn("position:sticky",tail)
        app=read("mobile/app.js")
        self.assertIn("ocr-cancelled",app); self.assertIn("terminate()",app)
        self.assertIn("20000",app)  # v694 per-tile timeout
        self.assertRegex(read("docs/index.html"),r"3\.10\.\d+")
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
if __name__=="__main__": unittest.main()
