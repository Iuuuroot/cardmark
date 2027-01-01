"""v3.10.664: real-device lag fix + no grey tap box."""
import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V664(unittest.TestCase):
    def test_perf_layer(self):
        css=read("mobile/style.css")
        tail=css[css.index("v3.10.664"):]
        self.assertIn("-webkit-tap-highlight-color:transparent",tail)
        self.assertIn("backdrop-filter:none!important",tail)
        self.assertIn(":focus:not(:focus-visible)",tail)
        self.assertIn("content-visibility:auto",tail)
        self.assertIn("will-change:auto",tail)
        self.assertIn(".sheet-card,.more-card",tail)
        self.assertIn("photo-back",read("mobile/index.html"))
        self.assertIn("ocr-timeout",read("mobile/app.js"))
        self.assertIn("border-radius:16px",tail)
        self.assertIn("theme-switching",tail)
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
if __name__=="__main__": unittest.main()
