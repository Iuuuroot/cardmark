"""v3.10.74: deck/folder meta lines wrap only at their
" · " separators — segments stay whole instead of
breaking mid-phrase when cover + star + check squeeze
the deck column (screenshot audit)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class MetaSegTests(unittest.TestCase):
    def test_helper_and_call_sites(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn("function metaSegs(text)", js)
        self.assertIn('split(" · ")', js)
        self.assertIn('class="meta-seg"', js)
        # deck list, folder head, folder-deck row
        self.assertGreaterEqual(js.count("metaSegs("), 5)
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(".meta-seg{white-space:nowrap}", css)
        # segmenting semantics mirror the JS split
        self.assertEqual(
            "80 張 · 到期 80 · 目前牌組".split(" · "),
            ["80 張", "到期 80", "目前牌組"])

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
