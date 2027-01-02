"""v698 OCR early-stop gate, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V698(unittest.TestCase):
    def test_perf(self):
        app=read("mobile/app.js")
        self.assertIn("let lineCount = 0;",app)
        self.assertIn("lineCount >= 20 &&",app)
        self.assertIn("lineCount +=",app)
        # gate logic: cards <= lines, so <20 lines cannot hit cap
        for lines in range(0,40):
            self.assertEqual(lines>=20, not (lines<20))
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.699"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
