"""v697 OCR invert hoist, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V697(unittest.TestCase):
    def test_perf(self):
        app=read("mobile/app.js")
        self.assertIn('const invert = mode === "invert";',app)
        self.assertIn("v0 > 95 ? 0 : 255",app)
        self.assertIn("v0 < 160 ? 0 : 255",app)
        self.assertNotIn('if (mode === "invert") v = 255 - v;',app)
        # equivalence: 255-v<160 <=> v>95 for all v
        for v in range(256):
            self.assertEqual(0 if 255-v<160 else 255,
                             0 if v>95 else 255)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{"3.10.698"})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
