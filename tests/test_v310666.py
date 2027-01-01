"""v3.10.666 perf/theme/OCR."""
import pathlib, unittest, json
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V666(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.666"):]
        self.assertIn("transition:none!important",tail)
        self.assertIn("contain:layout paint",tail)
        app=read("mobile/app.js")
        self.assertIn("yield between variants",app)
        import re; self.assertEqual(len(set(re.findall(r"3\.10\.\d+",read("docs/index.html")))),1)
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
if __name__=="__main__": unittest.main()
