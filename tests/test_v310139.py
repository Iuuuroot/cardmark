"""v3.10.384: reveal morphs the card height.

The answer rose in over 380ms but #card height (and the
grade row below it) jumped in one render() frame. Reveal
now measures before/after and WAAPI-morphs height 340ms
with the sheet curve; #card is overflow:hidden so the
answer is uncovered by the morph. Reduced motion instant.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RevealMorphTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function revealAnswer()")
        seg = js[i:i + 1600]
        self.assertIn("const fromH = cardNode ? cardNode.offsetHeight : 0", seg)
        self.assertIn("cardNode.animate([", seg)
        self.assertIn("duration: 340", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
