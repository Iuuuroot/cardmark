"""v3.10.384: deck inline-tag parity (Unicode + numeric).

Desktop _extract_tags harvests Unicode tags (#生物) and
leaves purely numeric #123 as question text. Mobile
parseDeck's extractTags was ASCII-only ([A-Za-z0-9]) with
no numeric filter: Chinese tags stayed in the question and
issue numbers were eaten as tags, so a deck round-tripping
phone -> desktop changed its questions. Mobile now mirrors
desktop (verified via node parseDeck against these cases).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckTagParityTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f._extract_tags("蘋果 #水果"), ("蘋果", ["水果"]))
        self.assertEqual(f._extract_tags("issue #123"), ("issue #123", []))
        self.assertEqual(f._extract_tags("x #2026考試 #a-b/c"),
                         ("x", ["2026考試", "a-b/c"]))
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.472: body also carries combining marks and
        # the harvest takes a full-width ＃ / node.js / c++.
        self.assertIn(r'"(?<!\\S)[#＃](" + body +', js)
        self.assertIn(r'"[\\p{L}\\p{N}\\p{M}][\\p{L}\\p{N}\\p{M}_\\-/]*"',
                      js)
        self.assertNotIn("#([A-Za-z0-9]", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
