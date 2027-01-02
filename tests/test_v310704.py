"""v704 sheet cover, toast stacking, and focus restore."""
import pathlib, unittest, json, re
ROOT = pathlib.Path(__file__).resolve().parent.parent

def read(p):
    return (ROOT / p).read_text(encoding="utf-8")

class V704(unittest.TestCase):
    def test_sheet_covers_status_gap(self):
        css = read("mobile/style.css")
        tail = css[css.index("v3.10.704"):]
        self.assertIn("contain:none!important", tail)
        self.assertIn("padding-top:env(safe-area-inset-top)", tail)
        self.assertIn("--sheet-z:70;z-index:var(--sheet-z)!important", tail)
        self.assertIn("--sheet-z:78;z-index:var(--sheet-z)!important", tail)
        self.assertIn("visibility:hidden!important", tail)
        self.assertIn("z-index:90", tail)
        self.assertNotIn("min-height:-webkit-fill-available", tail)
        js = read("mobile/app.js")
        hide = js.split("function hideSheet(id)", 1)[1].split("function closePage", 1)[0]
        self.assertNotIn("deactivateFocusTrap(id);", hide.split("setTimeout", 1)[0])
        self.assertIn("function scheduleSheetFocusRestore", js)
        self.assertIn("el.dataset.sheetToken !== gen", js)
        self.assertIn("visibility === \"hidden\"", js)
        ver = json.loads(read("package.json"))["version"]
        self.assertEqual(ver, __import__("flashdrill").__version__)
        self.assertIn('const CACHE = "cardmark-v' + ver + '"', read("mobile/sw.js"))
        self.assertIn("background:var(--bg)!important", css)

    def test_docs_version(self):
        docs = set(re.findall(r"3\.10\.\d+", read("docs/index.html")))
        self.assertEqual(docs, {__import__("flashdrill").__version__})
        ver = json.loads(read("package.json"))["version"]
        self.assertIn(ver, read("CHANGELOG.md").split("## [")[1])

    def test_release_note_plain_words(self):
        head = read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words", head)
        self.assertIn("白話", head)
        self.assertIn("real-device unverified", head)

if __name__ == "__main__":
    unittest.main()
