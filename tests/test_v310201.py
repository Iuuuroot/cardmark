"""v3.10.384: MC panel hidden guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McHiddenTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        seg = js[js.index("function renderMc"):js.index("function answerMc")]
        self.assertIn("setHidden(box", seg)
        self.assertNotIn("box.hidden", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
