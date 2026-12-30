"""v3.10.384: card speech keys normalise lazily.

cardSpeech normalised q and a into qKey/aKey on cache build,
but learnQueue only needs qSpeech/aSpeech non-empty — cold
Learn entry paid full-deck normalisation (~315ms at 20,000
cards in the sweep). Keys are now lazy getters, computed on
first access and cached in the entry.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class LazySpeechKeyTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function cardSpeech")
        seg = js[i:i + 1400]
        self.assertIn("defineProperties", seg)
        self.assertIn("get()", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
