"""v3.10.671 theme tap no forced reflow, backface hidden, docs sync previous."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V671(unittest.TestCase):
    def test_perf(self):
        app=read("mobile/app.js")
        seg=app[app.index("function beginThemeSwitch"):app.index("function beginThemeSwitch")+900]
        self.assertIn("no forced reflow on theme tap",seg)
        self.assertNotIn("void root.offsetHeight",seg)
        css=read("mobile/style.css"); tail=css[css.index("v3.10.671"):]
        self.assertIn("backface-visibility:hidden",tail)
        self.assertNotIn("perspective:",tail)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{__import__("flashdrill").__version__})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
