"""v3.10.571: backup re-checked, a key under any spelling
stays on the device and a listed-twice record keeps the
stronger counts (plain words).

Only the exact folded secret names were stripped, so
x-api-key / google_api_key / my_api_key / api_key_value /
gemini_token / access_token rode through make/parse/share
into the next file; and stats/daily in list shape kept the
later entry even when weaker/smaller, so a list-shaped
backup restored less progress than it carries.
"""
import json
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")

SECRET_KEYS = ("x-api-key", "google_api_key", "my_api_key",
               "api_key_value", "gemini_token",
               "access_token", "my_secret", "password_hint")


class SecretSpellings(unittest.TestCase):
    def test_make_backup_strips_any_spelling(self):
        for key in SECRET_KEYS:
            made = f.make_backup(
                {}, {}, {"theme": "dark", key: "SECRET",
                         "nested": {key: "SECRET2"}})
            self.assertNotIn("SECRET", json.dumps(made), key)

    def test_parse_and_share_strip_any_spelling(self):
        for key in SECRET_KEYS:
            parsed = f.parse_backup({
                "kind": "cardmark-backup", "backup_version": 1,
                "stats": {}, "daily": {},
                "settings": {key: "SECRET"}})
            self.assertNotIn("SECRET", json.dumps(parsed), key)
            self.assertNotIn("SECRET", f.share_pack_json(
                {"cards": [{"q": "a", key: "SECRET"}]}), key)

    def test_lookalikes_that_are_not_secrets_stay(self):
        made = f.make_backup({}, {}, {
            "token_count": 3, "secretary": "Ann"})
        self.assertEqual(made["settings"]["token_count"], 3)
        self.assertEqual(made["settings"]["secretary"], "Ann")


class ListedTwice(unittest.TestCase):
    def test_stats_list_keeps_stronger(self):
        stats = f._backup_stats_map([
            {"id": "a", "Right": 10, "question": "q",
             "answer": "x"},
            {"id": "a", "right": 1, "question": "q",
             "answer": "x"}])
        self.assertEqual(stats["a"]["right"], 10)
        stats = f._backup_stats_map([
            {"id": "a", "right": 1, "question": "q",
             "answer": "x"},
            {"id": "a", "right": 10, "question": "q",
             "answer": "x"}])
        self.assertEqual(stats["a"]["right"], 10)

    def test_daily_list_keeps_stronger_same_day(self):
        daily = f._backup_daily_map([
            {"date": "2026-01-01", "reviewed": 10,
             "correct": 9},
            {"date": "20260101", "reviewed": 1,
             "correct": 1}])
        self.assertEqual(
            daily, {"2026-01-01": {"reviewed": 10,
                                    "correct": 9}})

    def test_list_backup_merges_full_progress(self):
        backup = f.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": [
                {"id": "a", "right": 10, "question": "q",
                 "answer": "x"},
                {"id": "a", "right": 1, "question": "q",
                 "answer": "x"}],
            "daily": [
                {"date": "2026-01-01", "reviewed": 10,
                 "correct": 9},
                {"date": "20260101", "reviewed": 1,
                 "correct": 1}]})
        stats, daily, _settings = f.merge_backup(
            {}, {}, backup)
        self.assertEqual(
            next(iter(stats.values()))["right"], 10)
        self.assertEqual(daily["2026-01-01"]["reviewed"], 10)


class Wiring(unittest.TestCase):
    def test_mobile_mirrors(self):
        self.assertIn("function backupSecretKey", JS)
        self.assertIn("keepStronger(\n        out, "
                      "canonicalStatsKey(key)", JS)
        self.assertIn("validDayKey(", JS)

    def test_version_consistent(self):
        self.assertIn(f.__version__, JS)
        for name in ("package.json", "pyproject.toml",
                     "mobile/sw.js", "CHANGELOG.md",
                     ".github/workflows/build-apk.yml",
                     ".github/workflows/build-exe.yml"):
            self.assertIn(
                f.__version__,
                (ROOT / name).read_text(encoding="utf-8"),
                name)


if __name__ == "__main__":
    unittest.main()
