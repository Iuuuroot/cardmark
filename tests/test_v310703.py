"""v703 sheets above header (real-device: theme top still broken)."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V703(unittest.TestCase):
    def test_sheet_above_header(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.703"):]
        ver=json.loads(read("package.json"))["version"]
        self.assertIn("--sheet-z:50;z-index:var(--sheet-z)",tail)
        self.assertIn("--sheet-z:58;z-index:var(--sheet-z)",tail)
        self.assertIn("#theme-sheet",tail)
        self.assertIn("body.sheet-open header{visibility:hidden!important}",tail)
        self.assertIn(".sheet-card{border-top:none!important}",tail)
        self.assertIn("#theme-sheet .theme-card{width:100%",tail)
        self.assertIn("height:100dvh;max-height:none;border-radius:0",tail)
        self.assertIn("padding-top:calc(12px + env(safe-area-inset-top))",tail)
        self.assertIn('const CACHE = "cardmark-v'+ver+'"',read("mobile/sw.js"))
        # header tier stays below sheets
        self.assertIn("header{position:sticky;top:0;z-index:40",css)
        # v702 opaque backdrop stays
        self.assertIn('[id$="-sheet"],#sheet{background:var(--bg)!important;',css)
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
            self.assertIn("v3.10.703",read(wf))
if __name__=="__main__": unittest.main()
