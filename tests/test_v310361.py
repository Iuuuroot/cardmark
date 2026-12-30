"""v3.10.384 backup decks move between phone and desktop."""
import base64, json, pathlib, tempfile, unittest
from unittest import mock
import flashdrill as f
import flashdrill_app as app
class T(unittest.TestCase):
    def test_mobile_backup_decks_import_desktop(self):
        png = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()
        bak = f.parse_backup(json.dumps({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {}, "daily": {}, "settings": {},
            "decks": [{"name": "手機牌組", "cards": [
                {"q": "apple", "a": "蘋果", "tags": ["fruit"]},
                {"q": f"![photo](data:image/png;base64,{png}) ?",
                 "a": "貓"}]}]}))
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            with mock.patch.object(app, "app_data_dir",
                                   return_value=root):
                state = app.AppState(
                    stats_file=root / "stats.json")
                state.apply_backup(bak, "merge")
                self.assertEqual(len(state.cards), 2)
                self.assertIn("assets/photo-",
                              state.cards[1].question)
                state.apply_backup(bak, "merge")
                self.assertEqual(state.last_backup_deck_cards, 0)
                out = state.make_backup({})
                self.assertEqual(len(out["decks"]), 1)
                self.assertIn("data:image/png", json.dumps(out))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
