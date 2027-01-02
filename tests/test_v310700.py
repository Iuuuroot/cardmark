"""v700 OCR sum-compare, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V700(unittest.TestCase):
    def test_perf(self):
        app=read("mobile/app.js")
        self.assertNotIn(">> 8",app)
        self.assertIn(">= 24576 ? 0 : 255",app)
        self.assertIn("< 40960 ? 0 : 255",app)
        for s in range(65281):
            self.assertEqual((s>>8)<160, s<40960)
            self.assertEqual((s>>8)>95, s>=24576)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.699"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
