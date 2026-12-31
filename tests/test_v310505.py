"""v3.10.505: backup re-checked, a look-alike field is
the same field.

Only exact spellings were read, so a backup carrying
Stats / full-width decks / backupVersion restored
"successfully" with progress and decks silently left
behind, a newer backupVersion: 2 read as version 0, a
full-width kind was rejected as not a backup, a deck
written Name/Cards (cards Q/A) was rejected as damaged,
the phone rejected a full-width version digit desktop
accepted (and desktop accepted "1_0" the phone
rejected), and a Gemini key under a look-alike settings
key rode through the secret strip into the next export.
"""
import copy
import json
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


BASE = {
    "kind": "cardmark-backup",
    "backup_version": 1,
    "stats": {"x": {"right": 3, "wrong": 1}},
    "daily": {"2026-12-31": {"reviewed": 4, "correct": 3}},
    "decks": [{"name": "D",
               "cards": [{"q": "apple", "a": "蘋果"}]}],
    "settings": {"language": "zh"},
}


def parse(mod):
    return f.parse_backup(json.loads(json.dumps(mod)))


class V310505Backup(unittest.TestCase):
    def test_look_alike_top_level_fields_restore(self):
        for mod in (
                {"kind": "cardmark-backup",
                 "backup_version": 1,
                 "Stats": BASE["stats"],
                 "Daily": BASE["daily"],
                 "Decks": BASE["decks"],
                 "Settings": BASE["settings"]},
                {"ｋｉｎｄ": "cardmark-backup",
                 "ｂａｃｋｕｐ＿ｖｅｒｓｉｏｎ": 1,
                 "ｓｔａｔｓ": BASE["stats"],
                 "ｄｅｃｋｓ": BASE["decks"]},
                {"kind": "cardmark-backup",
                 "backup-version": 1,
                 "stats": BASE["stats"],
                 "decks": BASE["decks"]}):
            got = parse(mod)
            self.assertTrue(got["stats_present"], mod.keys())
            self.assertEqual(list(got["stats"]), ["x"])
            self.assertEqual(
                got["decks"][0]["cards"][0]["q"], "apple")
            self.assertEqual(got["dropped"]["cards"], 0)
        # The canonical spelling wins over a twin.
        got = parse({**BASE, "Stats": {"y": {"right": 9}}})
        self.assertEqual(list(got["stats"]), ["x"])

    def test_look_alike_kind_and_version(self):
        for kind in ("ｃａｒｄｍａｒｋ－ｂａｃｋｕｐ",
                     "CardMark_Backup", "cardmark backup"):
            got = parse({**BASE, "kind": kind})
            self.assertTrue(got["stats_present"], kind)
        with self.assertRaises(ValueError):
            parse({**BASE, "kind": "cardmark-share"})
        # Full-width digit is the same version number.
        got = parse({**BASE, "backup_version": "１"})
        self.assertTrue(got["stats_present"])
        # A newer version under a look-alike key is newer,
        # not version 0.
        mod = {k: v for k, v in BASE.items()
               if k != "backup_version"}
        with self.assertRaises(ValueError):
            parse({**mod, "backupVersion": 2})
        # "1_0" is damaged on both sides now.
        with self.assertRaises(ValueError):
            parse({**BASE, "backup_version": "1_0"})

    def test_look_alike_deck_and_card_keys(self):
        got = parse({**BASE, "decks": [{
            "Name": "D", "Id": "deck-9",
            "Cards": [{"Q": "apple", "A": "蘋果",
                       "Tags": ["fruit"],
                       "Cloze": True}]}]})
        deck = got["decks"][0]
        self.assertEqual(deck["name"], "D")
        self.assertEqual(deck["id"], "deck-9")
        self.assertEqual(deck["cards"], [{
            "q": "apple", "a": "蘋果", "tags": ["fruit"],
            "hint": "", "cloze": True}])
        self.assertEqual(got["dropped"]["cards"], 0)

    def test_look_alike_secret_key_never_rides(self):
        secrets = {
            "gemini_api_key": "S1",
            "Gemini_Api_Key": "S2",
            "ｇｅｍｉｎｉ＿ａｐｉ＿ｋｅｙ": "S3",
            "gemini-api-key": "S4",
            " api_key ": "S5",
            "language": "zh",
        }
        got = parse({**BASE, "settings": secrets})
        self.assertEqual(got["settings"], {"language": "zh"})
        made = f.make_backup({}, settings=copy.deepcopy(secrets))
        self.assertEqual(made["settings"], {"language": "zh"})
        merged = f.merge_backup(
            {}, {}, {"stats": {}, "daily": {},
                     "settings": copy.deepcopy(secrets)})
        self.assertEqual(merged[2], {"language": "zh"})

    def test_desktop_settings_strip_look_alike(self):
        import flashdrill_app as app
        cleaned = app.clean_settings({
            "Gemini_Api_Key": "S",
            "ｇｅｍｉｎｉ＿ｋｅｙ": "S2",
            "language": "zh"})
        self.assertNotIn("Gemini_Api_Key", cleaned)
        self.assertNotIn("ｇｅｍｉｎｉ＿ｋｅｙ", cleaned)
        self.assertEqual(cleaned["language"], "zh")

    def test_mobile_mirror_wiring(self):
        js = read("mobile", "app.js")
        for needle in ("function backupFold",
                       "function aliasField",
                       "stripBackupSecrets(settings)",
                       "stripBackupSecrets(\n    canonicalSettings(backup.settings))",
                       "backupKindOk(data.kind)"):
            self.assertIn(needle, js)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)


if __name__ == "__main__":
    unittest.main()
