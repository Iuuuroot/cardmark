"""v3.10.74: suspend card."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SuspendTests(unittest.TestCase):
    def test_practice_scope_excludes_suspended(self):
        cards = [f.Card("q1","a1"), f.Card("q2","a2")]
        stats = {cards[0].id: {"suspended": True}}
        got = f.practice_scope_cards(cards, stats, "all")
        self.assertEqual([c.question for c in got], ["q2"])
    def test_mobile_wiring(self):
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('id="suspend"', html)
        self.assertIn('id="restore-suspended"', html)
        self.assertIn("rec.suspended", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__":
    unittest.main()
