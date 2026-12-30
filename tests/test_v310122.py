"""v3.10.384: MC buildable check is linear, not quadratic.

mcBuildableCards used to call makeMultipleChoice per card,
rescanning the whole pool each time: measured 92ms at 500
cards, 701ms at 2,000, 2,858ms at 4,000 — entering
multiple-choice mode on a 20,000-card deck froze ~70s.
One counting pass over the pool (total / per-id / per-key /
per-(id,key)) now answers each card in O(1); 20,000 cards
measure ~171ms.  Equivalence with the old filter was fuzzed
over 20,000 random decks (duplicate ids, empty/punct-only
answers, pool subsets): 0 differences.  Gemini flash-lite
concurred with the counting condition; its empty-own-answer
caveat was measured wrong locally (a blank answer still
builds, as before).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McBuildableLinearTests(unittest.TestCase):
    def test_no_per_card_pool_scan(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        body = js.split("function mcBuildableCards")[1] \
                 .split("\n}\n")[0]
        self.assertNotIn("makeMultipleChoice(", body)
        self.assertIn("byIdA", body)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
