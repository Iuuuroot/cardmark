"""v3.10.562: performance re-checked, big decks stop
re-reading their own labels.

Every dashboard / forecast / Learn / deck-list sweep folded
every stored card id and every progress field name character
by character, even in the exact stored shape (10,000 ids,
~43ms a sweep in _alias_stats_index alone; dashboard ~116ms,
statistics page ~190ms locally).  Canonical ids and field
names now take a fast path; only look-alike spellings take
the full fold, with identical results.
"""
import json
import pathlib
import subprocess
import unittest
from unittest import mock

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class CanonicalFastPath(unittest.TestCase):
    def test_exact_id_never_folds(self):
        with mock.patch.object(
                f, "_record_fold",
                side_effect=AssertionError("folded")):
            self.assertEqual(
                f._canonical_stats_key("abcdef0123456789"),
                "abcdef0123456789")
            self.assertIsNone(f._alias_stats_index(
                {"abcdef0123456789": {"right": 1},
                 "0123456789abcdef": {"right": 2}}))

    def test_lookalike_ids_still_fold(self):
        self.assertEqual(
            f._canonical_stats_key("ABCDEF0123456789"),
            "abcdef0123456789")
        self.assertEqual(
            f._canonical_stats_key(
                "ａｂｃｄｅｆ０１２３４５６７８９"),
            "abcdef0123456789")
        self.assertEqual(
            f._canonical_stats_key(" abcdef0123456789 "),
            "abcdef0123456789")
        self.assertEqual(
            f._canonical_stats_key("not-an-id"), "not-an-id")
        alias = f._alias_stats_index(
            {"ABCDEF0123456789": {"right": 3}})
        self.assertEqual(
            alias["abcdef0123456789"], {"right": 3})

    def test_record_fold_already_folded(self):
        self.assertEqual(f._record_fold("lastreviewed"),
                         "lastreviewed")
        self.assertEqual(f._record_fold("Last_Reviewed"),
                         "lastreviewed")
        self.assertEqual(f._record_fold("ｌａｓｔ"), "last")


class SweepEquivalence(unittest.TestCase):
    REC = {"right": 0, "wrong": 2, "reps": 0, "interval": 6,
           "ease": 2.5, "due": "2027-01-05",
           "last_reviewed": "2026-12-30"}

    def test_canonical_record_reads_same(self):
        rec = dict(self.REC)
        self.assertFalse(f._record_favorite(rec))
        self.assertFalse(f._is_suspended(rec))
        self.assertEqual(f._record_counts(rec), (0, 2, 0))
        self.assertEqual(f._raw_counts(rec), (0, 2))
        self.assertEqual(
            f._record_day(rec, "due").isoformat(),
            "2027-01-05")

    def test_lookalike_record_reads_same(self):
        rec = dict(self.REC)
        rec.update({"Right": 3, "Favorite": "★",
                    "Suspended": True, "Due": "2027-02-01"})
        self.assertTrue(f._record_favorite(rec))
        self.assertTrue(f._is_suspended(rec))
        # Exact due wins; alias counter still counts.
        self.assertEqual(
            f._record_day(rec, "due").isoformat(),
            "2027-01-05")
        self.assertEqual(f._record_count(rec, "right"), 3)
        rec2 = {"收藏": True, "ｓｕｓｐｅｎｄｅｄ": "yes"}
        self.assertTrue(f._record_favorite(rec2))
        self.assertTrue(f._is_suspended(rec2))

    def test_favorite_and_hint_words(self):
        self.assertFalse(f._is_favorite_key("interval"))
        self.assertTrue(f._is_favorite_key("FAVORITE"))
        self.assertTrue(f._is_favorite_key(" is_favorite "))
        self.assertIsNone(f._is_hint_key("interval"))
        self.assertEqual(f._is_hint_key("EXAMPLE"), "example")
        self.assertEqual(f._is_hint_key("提示"), "提示")

    def test_daily_count_words(self):
        entry = {"reviewed": 5, "correct": 3}
        self.assertEqual(f._daily_count(entry, "reviewed"), 5)
        self.assertEqual(f._daily_count(entry, "correct"), 3)
        alias = {"Reviewed": 7, "ｃｏｒｒｅｃｔ": 4}
        self.assertEqual(f._daily_count(alias, "reviewed"), 7)
        self.assertEqual(f._daily_count(alias, "correct"), 4)


class MobileMirror(unittest.TestCase):
    def test_mobile_fast_paths_same_answers(self):
        script = (
            "const m=require('./mobile/app.js');"
            "console.log(JSON.stringify(["
            "m.canonicalStatsKey('abcdef0123456789'),"
            "m.canonicalStatsKey('ABCDEF0123456789'),"
            "m.recordFavorite({interval:6,right:1}),"
            "m.recordFavorite({interval:6,Favorite:'★'}),"
            "m.recordSuspended({interval:6,right:1}),"
            "m.recordSuspended({interval:6,Suspended:true}),"
            "m.recordCount({right:0,interval:6,Right:3},"
            "'right')]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(
            json.loads(out.stdout),
            ["abcdef0123456789", "abcdef0123456789",
             False, True, False, True, 3])

    def test_wiring(self):
        app = read("mobile", "app.js")
        self.assertIn("const RECORD_KEY_SET = new Set", app)
        self.assertIn("RECORD_KEY_SET.has(key)", app)
        self.assertNotIn("RECORD_KEYS.includes(key)", app)
        core = read("flashdrill.py")
        self.assertIn("_CARD_ID_RE", core)
        self.assertIn("key not in _RECORD_KEY_SET", core)


class VersionConsistency(unittest.TestCase):
    def test_version_everywhere(self):
        version = f.__version__
        self.assertTrue(version.startswith("3.10."))
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f'const CACHE = "cardmark-v{version}";',
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        changelog = read("CHANGELOG.md")
        self.assertIn(f"## [{version}]", changelog)
        top = changelog.split("## [", 2)[1]
        self.assertIn("plain words", top)
        self.assertIn("Gemini photo cards", top)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = [line for line in
                     read(".github", "workflows", wf)
                     .splitlines()
                     if line.strip().startswith("- **v3.10.")]
            self.assertEqual(len(notes), 5, wf)
            self.assertIn(f"v{version}", notes[0])
            self.assertIn("plain words", notes[0])
            self.assertIn("Gemini photo cards", notes[0])


if __name__ == "__main__":
    unittest.main()
