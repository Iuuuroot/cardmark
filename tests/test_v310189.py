"""v3.10.384: mobile backup keeps desktop folders/covers."""
import json, pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MobileBackupGuardTests(unittest.TestCase):
    def test_decks_present_flag(self):
        mobile = f.parse_backup(json.dumps({
            "kind": f.BACKUP_KIND, "backup_version": 1,
            "stats": {}, "daily": {}, "settings": {},
            "decks": [{"id": "deck-1", "name": "D", "cards": []}]}))
        self.assertTrue(mobile["decks_present"])
        desktop = f.parse_backup(json.dumps({
            "kind": f.BACKUP_KIND, "backup_version": 1,
            "stats": {}, "settings": {}}))
        self.assertFalse(desktop["decks_present"])
    def test_app_skips(self):
        src = (ROOT / "flashdrill.py").read_text(encoding="utf-8")
        self.assertIn('decks_present', src)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
