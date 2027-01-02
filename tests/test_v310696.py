"""v696 OCR canvas reuse, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V696(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.696"):]
        self.assertIn(".local-preview-label{contain:layout style}",tail)
        self.assertNotIn("contain:paint",tail)
        app=read("mobile/app.js")
        self.assertIn("let ocrCanvas = null, ocrCtx = null;",app)
        self.assertIn("if (c.width !== plan.width || c.height !== tile.height)",app)
        self.assertNotIn('c.width = plan.width; c.height = tile.height;\n    const ctx',app)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.695"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
