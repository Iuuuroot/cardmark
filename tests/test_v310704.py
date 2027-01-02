"""v704 sheet covers the status-bar gap above every bottom sheet."""
import pathlib, unittest, json, re
ROOT = pathlib.Path(__file__).resolve().parent.parent

def read(p):
    return (ROOT / p).read_text(encoding="utf-8")

class V704(unittest.TestCase):
    def test_sheet_covers_status_gap(self):
        css = read("mobile/style.css")
        tail = css[css.index("v3.10.704"):]
        self.assertIn("contain:none!important", tail)
        self.assertIn("min-height:100dvh", tail)
        self.assertIn("padding-top:env(safe-area-inset-top)", tail)
        self.assertIn("--sheet-z:70;z-index:var(--sheet-z)!important", tail)
        self.assertIn("--sheet-z:78;z-index:var(--sheet-z)!important", tail)
        self.assertIn("visibility:hidden!important", tail)
        self.assertIn("html:has(> body > [id$=\"-sheet\"]:not([hidden]))", tail)
        js = read("mobile/app.js")
        self.assertIn(
            'document.documentElement.classList.toggle("sheet-open", open)',
            js)
        ver = json.loads(read("package.json"))["version"]
        self.assertIn('const CACHE = "cardmark-v' + ver + '"', read("mobile/sw.js"))
        self.assertIn('background:var(--bg)!important', css)

    def test_docs_version(self):
        docs = set(re.findall(r"3\.10\.\d+", read("docs/index.html")))
        self.assertEqual(docs, {"3.10.702"})
        ver = json.loads(read("package.json"))["version"]
        self.assertIn(ver, read("CHANGELOG.md").split("## [")[1])
        self.assertIn("status-bar gap", read("CHANGELOG.md").split("## [")[1])

    def test_release_note_plain_words(self):
        head = read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words", head)
        self.assertIn("白話", head)
        self.assertIn("real-device unverified", head)

if __name__ == "__main__":
    unittest.main()
