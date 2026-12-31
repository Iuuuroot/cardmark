"""v3.10.462: backup/restore re-checked — damaged decks
reported, no key rides along, one version rule both sides.

A deck whose cards field was damaged/missing survived on
the phone as an EMPTY deck with dropped=0, so overwrite
restore replaced real decks with it and the confirm sheet
never warned (desktop dropped and counted it).  A Gemini
key smuggled into backup settings passed the core
make/parse/merge path untouched.  backup_version True/1.9/
-3 restored on desktop (int() coercion) while the phone
rejected or misread the same file as "newer version", and
null read as absent on the phone only.  Duplicate deck ids
kept both copies on desktop, so folder/cover remapping
landed on the last deck with that id (phone dedupes).
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


def backup(**over):
    data = {"kind": "cardmark-backup", "backup_version": 1,
            "stats": {}, "daily": {}, "decks": []}
    data.update(over)
    return data


class DamagedDeckReported(unittest.TestCase):
    def test_damaged_deck_dropped_and_counted(self):
        parsed = flashdrill.parse_backup(backup(decks=[
            {"name": "Good",
             "cards": [{"q": "a", "a": "b"}]},
            {"name": "Bad", "cards": "junk"},
            {"name": "Empty", "cards": []}]))
        self.assertEqual(
            [d["name"] for d in parsed["decks"]],
            ["Good", "Empty"])
        self.assertEqual(parsed["dropped"]["decks"], 1)

    def test_only_damaged_deck_rejects(self):
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(backup(decks=[
                {"name": "Bad", "cards": "junk"}]))
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(backup(decks=[
                {"name": "Bad"}]))

    def test_duplicate_deck_ids_first_keeps_id(self):
        parsed = flashdrill.parse_backup(backup(decks=[
            {"id": "x", "name": "A",
             "cards": [{"q": "1", "a": "2"}]},
            {"id": "x", "name": "B",
             "cards": [{"q": "3", "a": "4"}]}]))
        self.assertEqual(parsed["decks"][0].get("id"), "x")
        self.assertNotIn("id", parsed["decks"][1])
        # Export keeps ids as-is (unique file paths there).
        made = flashdrill.make_backup({}, {}, {}, decks=[
            {"id": "x", "name": "A", "cards": []},
            {"id": "x", "name": "B", "cards": []}])
        self.assertEqual(
            [d.get("id") for d in made["decks"]], ["x", "x"])


class NoKeyRidesAlong(unittest.TestCase):
    SECRETS = {"api_key": "S", "gemini_api_key": "S",
               "gemini_key": "S", "apiKey": "S",
               "geminiApiKey": "S", "geminiKey": "S"}

    def test_make_parse_merge_strip_secrets(self):
        settings = {**self.SECRETS, "theme": "dark"}
        made = flashdrill.make_backup({}, {}, settings)
        self.assertEqual(made["settings"], {"theme": "dark"})
        parsed = flashdrill.parse_backup(
            backup(settings=settings))
        self.assertEqual(parsed["settings"],
                         {"theme": "dark"})
        _stats, _daily, merged = flashdrill.merge_backup(
            {}, {}, {"stats": {}, "daily": {},
                     "settings": settings})
        self.assertEqual(merged, {"theme": "dark"})


class OneVersionRule(unittest.TestCase):
    def test_junk_versions_damaged(self):
        for version in (True, 1.9, -3, "1.5", None, "x", []):
            with self.assertRaises(ValueError, msg=repr(version)):
                flashdrill.parse_backup(
                    backup(backup_version=version))

    def test_legal_versions_still_restore(self):
        for version in (0, 1, "1", 1.0):
            flashdrill.parse_backup(
                backup(backup_version=version))
        data = backup()
        del data["backup_version"]  # absent = oldest
        flashdrill.parse_backup(data)
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(backup(backup_version=2))


class MobileMirror(unittest.TestCase):
    def test_mobile_mirror(self):
        self.assertIn("Array.isArray(d.cards)", JS)
        self.assertIn("Number.isInteger(backupVersionOf(v))", JS)
        # v3.10.505: folded secret keys, stripped centrally
        self.assertIn('"geminiapikey", "geminikey", "apikey"', JS)
        self.assertIn("stripBackupSecrets(settings)", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f"cardmark-v{flashdrill.__version__}",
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
