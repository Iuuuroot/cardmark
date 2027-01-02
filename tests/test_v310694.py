"""v694 local OCR tiling anti-freeze, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V694(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.694"):]
        self.assertIn(".test-kind{contain:layout style}",tail)
        app=read("mobile/app.js")
        for s in ["function ocrTilePlan","ocrTileCanvas",
                  "ocr-timeout","ocr-cancelled",
                  "if (ocrRunning) { cancelOcr(); return; }"]:
            self.assertIn(s,app)
        self.assertIn("1400 / w",app)
        self.assertNotIn("1600 / w",app)
        self.assertNotIn("contain:paint",tail)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.699"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
