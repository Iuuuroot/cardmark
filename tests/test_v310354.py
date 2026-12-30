"""v3.10.383 desktop suspend/restore + suspendedUntil preserved."""
import json, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_until_survives_clean_and_json(self):
        rec = f._clean_record({"right": 1, "suspended": True,
                               "suspendedUntil": 1893456000000})
        self.assertEqual(rec["suspendedUntil"], 1893456000000)
        bak = f.parse_backup(json.dumps({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {"a": {"right": 1, "suspended": True,
                            "suspendedUntil": 1893456000000}},
            "daily": {}, "settings": {}}))
        self.assertEqual(
            bak["stats"]["a"]["suspendedUntil"], 1893456000000)
    def test_suspend_restore_cycle(self):
        card = f.Card(question="apple", answer="蘋果")
        stats = {}
        f.set_suspended(stats, card, True, now_ms=1700000000000)
        self.assertTrue(f.is_suspended_card(stats, card))
        self.assertEqual(
            stats[card.id]["suspendedUntil"],
            1700000000000 + 7 * 86400000)
        self.assertEqual(f.auto_restore_suspended(
            stats, now_ms=1700000000000 + 8 * 86400000), 1)
        self.assertFalse(f.is_suspended_card(stats, card))
        f.set_suspended(stats, card, True, now_ms=1700000000000)
        self.assertEqual(f.restore_suspended(stats), 1)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
