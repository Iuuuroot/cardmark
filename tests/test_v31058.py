"""v3.10.74: suspend card."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SuspendTests(unittest.TestCase):
    def test_legacy_suspended_restored_before_scope(self):
        cards = [f.Card("q1","a1"), f.Card("q2","a2")]
        stats = {cards[0].id: {"suspended": True}}
        self.assertEqual(f.restore_suspended(stats), 1)
        got = f.practice_scope_cards(cards, stats, "all")
        self.assertEqual([c.question for c in got], ["q1", "q2"])
    def test_mobile_wiring(self):
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertNotIn('id="suspend"', html)
        self.assertNotIn('id="restore-suspended"', html)
        self.assertIn("delete rec.suspended", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
