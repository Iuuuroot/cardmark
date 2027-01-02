"""v695 OCR second bottleneck, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V695(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.695"):]
        self.assertIn(".local-preview-row{contain:layout style}",tail)
        self.assertNotIn("contain:paint",tail)
        app=read("mobile/app.js")
        self.assertIn("(77 * px[i] + 150 * px[i + 1] +",app)
        self.assertIn("29 * px[i + 2]) >= 24576",app)
        self.assertNotIn("0.299 * px[i]",app)
        self.assertIn("pct !== report._last",app)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.699"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
