"""v702 sheet top opaque mask (real-device: More top still broken)."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V702(unittest.TestCase):
    def test_sheet_top_opaque(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.702"):]
        self.assertIn('[id$="-sheet"],#sheet{background:var(--bg)!important;',tail)
        self.assertIn('[id$="-sheet"]::before,#sheet::before',tail)
        self.assertIn("height:calc(48px + env(safe-area-inset-top) + 28px)",tail)
        self.assertIn("background:var(--bg);pointer-events:none",tail)
        self.assertIn(".sheet-card{position:relative;z-index:1;",tail)
        self.assertIn("opacity:1!important",tail)
        self.assertIn("overscroll-behavior:none",tail)
        self.assertIn("body.sheet-open .today-start{visibility:hidden!important}",tail)
        self.assertIn("sheet.parentElement !== document.body",read("mobile/app.js"))
        self.assertNotIn("backdrop-filter",tail)
        # v701 title fix stays
        self.assertIn(".more-card{background:var(--bg)!important}",css)
    def test_docs_version(self):
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{__import__("flashdrill").__version__})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
        for wf in [".github/workflows/build-apk.yml",".github/workflows/build-exe.yml"]:
            self.assertIn("plain words",read(wf))
if __name__=="__main__": unittest.main()
