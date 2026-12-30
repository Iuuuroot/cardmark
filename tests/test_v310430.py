"""v3.10.430: backup restore in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()

PARTIAL = {
    "kind": "cardmark-backup", "backup_version": 1,
    "decks": [{"name": "A", "cards": [{"q": "q", "a": "a"}, {}]},
              None],
    "stats": {"x": {"right": 1}, "y": "junk"},
    "daily": {"2026-01-01": {"reviewed": 1, "correct": 1},
              "bad": {"reviewed": "x"}},
    "settings": {
        "folders": [{"id": "f", "name": "F", "decks": ["d1"]}, None],
        "deck_covers": {"d1": {"color": "sky", "icon": "book"},
                        "zz": {"color": "no", "icon": "no"}}},
}


class BackupRestorePlainWords(unittest.TestCase):
    def test_partial_damage_reported_not_hidden(self):
        # Desktop used to drop damaged entries silently and
        # show only the date, so overwrite could be chosen
        # believing the backup was whole (mobile parity).
        parsed = flashdrill.parse_backup(dict(PARTIAL))
        self.assertEqual(parsed["dropped"], {
            "decks": 1, "cards": 1, "stats": 1, "daily": 1,
            "folders": 1, "covers": 1})
        summary = flashdrill.backup_summary(parsed)
        self.assertEqual(summary["dropped"], 6)
        self.assertEqual(
            (summary["decks"], summary["cards"],
             summary["stats"], summary["daily"],
             summary["folders"], summary["covers"]),
            (1, 1, 1, 1, 1, 1))
        self.assertTrue(summary["has_decks"])

    def test_whole_and_deckless_backups(self):
        whole = flashdrill.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {"x": {"right": 1}}, "daily": {},
            "decks": [{"name": "A",
                       "cards": [{"q": "q", "a": "a"}]}]})
        self.assertEqual(
            flashdrill.backup_summary(whole)["dropped"], 0)
        deckless = flashdrill.parse_backup({
            "kind": "cardmark-backup", "stats": {}})
        summary = flashdrill.backup_summary(deckless)
        self.assertFalse(summary["has_decks"])
        self.assertEqual(summary["dropped"], 0)
        self.assertEqual(flashdrill.backup_summary(None)["decks"], 0)

    def test_merge_never_deletes_current(self):
        # The plain-words promise is real: merge keeps local
        # progress the backup lacks / is older than.
        current = {"keep": {"right": 5, "wrong": 0,
                            "last_reviewed": "2026-01-02"}}
        backup = flashdrill.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {"keep": {"right": 1, "wrong": 0,
                               "last_reviewed": "2026-01-01"}},
            "daily": {}})
        stats, _, _ = flashdrill.merge_backup(
            current, {}, backup, mode="merge")
        self.assertEqual(stats["keep"]["right"], 5)

    def test_plain_words_both_platforms(self):
        for text in (JS, APP):
            self.assertIn("不會刪掉你現在的牌組與進度", text)
            self.assertIn(
                "never deletes your current decks", text)
            self.assertIn("不確定就選合併", text)
            self.assertIn("If unsure, choose merge", text)
        # Desktop confirm sheet wires counts + warnings.
        self.assertIn("flashdrill.backup_summary(backup)", APP)
        self.assertIn('"backup_dropped"', APP)
        self.assertIn('"backup_no_decks"', APP)
        self.assertIn("損壞資料已被略過", APP)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
