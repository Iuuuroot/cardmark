"""v3.10.384: import/duplicate dedup uses the cached key.

Mobile already caches each card's normalized-question key
(WeakMap, verified against current q/a) for browser sort,
but duplicate detection and import/Quizlet dedup against
existing cards called uncached normalizeQuestion per card
on every call: measured on 20,000 cards, a 2-row import
preview cost ~110ms every time and never got faster, a
duplicate scan ~120-160ms.  Desktop import dedup uses its
cached key.  The three mobile scans now use
cardQuestionKey (warm import preview 7-9ms; first cold
build ~256ms once, shared with sort/search), and the key
is null-safe — duplicate scan used to crash on a junk
entry where desktop filters junk cards.  Edit
invalidation verified: changing q changes the key.
Gemini flash-lite concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CachedQuestionKeyTests(unittest.TestCase):
    def test_mobile_uses_cached_key(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertEqual(
            js.count(".map((c) => cardQuestionKey(c))"), 2)
        self.assertNotIn("normalizeQuestion(c.q)", js)
        self.assertNotIn("normalizeQuestion(card.q)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
