"""v3.10.384: reveal morph cancelled on card advance."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RevealCancelTests(unittest.TestCase):
    def test_cancel_wired(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function cancelRevealAnims()", js)
        self.assertGreaterEqual(js.count("cancelRevealAnims();"), 2)
        self.assertIn("revealAnims.push(cardNode.animate", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
