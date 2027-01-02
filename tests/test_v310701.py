"""v701 Gemini-only photo cards, opaque More title, theme icons, Apple type."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V701(unittest.TestCase):
    def test_gemini_only(self):
        app=read("mobile/app.js"); html=read("mobile/index.html")
        for bad in ["photo-local","local-preview","local-fallback",
                    "Tesseract","TextDetector","本機做卡","fallbackLocal"]:
            self.assertNotIn(bad,app); self.assertNotIn(bad,html)
        self.assertIn('$("photo-auto")',app)
        self.assertIn("怎麼取得 Key",app)
        self.assertIn('id="gemini-guide-sheet"',html)
        desk=read("flashdrill_app.py")
        for bad in ["photo_local","_local_photo_cards","cardmark_ocr","本機做卡"]:
            self.assertNotIn(bad,desk)
        self.assertIn("_auto_photo_cards",desk)
        self.assertNotIn("tesseract",read("package.json").lower())
        self.assertNotIn("Bundle offline OCR",read(".github/workflows/build-apk.yml"))
        self.assertNotIn("Bundle Tesseract",read(".github/workflows/build-exe.yml"))
        self.assertNotIn("TextDetector",read("docs/index.html"))
    def test_more_title_icons_type(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.701"):]
        self.assertIn(".sheet-card>.sheet-grabber{background:var(--bg)}",tail)
        self.assertIn(".more-card{background:var(--bg)!important}",tail)
        self.assertIn("color-mix(in srgb,var(--accent) 58%,#3a3a3c)",tail)
        self.assertIn("color-mix(in srgb,var(--red) 62%,#3a3a3c)",tail)
        self.assertIn('"SF Pro Text","PingFang TC"',tail)
        self.assertIn('"SF Pro Display","PingFang TC"',tail)
        self.assertNotIn("backdrop-filter",tail.replace("no blur",""))
    def test_docs_version(self):
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{__import__("flashdrill").__version__})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
