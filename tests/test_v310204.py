"""v3.10.384: browser sheet writes guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BrowserSheetTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        seg = js[js.index("function renderBrowser"):js.index("function renderBrowser")+1200]
        self.assertIn('setAttr(b, "aria-pressed"', seg)
        self.assertIn("setDisabled($(id), locked)", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
