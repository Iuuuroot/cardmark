"""v3.10.384 desktop suspend/restore + suspendedUntil preserved."""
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
    def test_legacy_suspended_returns_to_practice(self):
        card = f.Card(question="apple", answer="蘋果")
        stats = {card.id: {"suspended": True,
                           "suspendedUntil": 1}}
        self.assertEqual(f.restore_suspended(stats), 1)
        self.assertFalse(f.is_suspended_card(stats, card))
        got = f.practice_scope_cards([card], stats, "all")
        self.assertEqual([c.question for c in got], ["apple"])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
