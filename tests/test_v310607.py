"""v3.10.607: performance re-checked, mistake/today/due
sweeps stop folding canonical fields.

Counters and days already skipped canonical record fields
(v562/v592), but the recent-results window, last-wrong
stamp, missing-due scan and suspended flag still stripped
and folded right/reps/last_reviewed on every card of every
mistake-book, today-picks and dashboard sweep (10,000
cards locally: desktop legacy mistake sweep ~68ms, clean
window ~56ms; phone ~13ms / ~15ms).  Canonical fields
cannot alias to another field, so those scans now skip
them (a C-level subset test when the record carries only
canonical fields) and only a look-alike initial can fold.

The desktop clean-window fast path also ignored a longer
look-alike window the phone plainly read (a just-missed
card scored 0 beside its recentResults misses) and crashed
on an unhashable junk entry ([[0]]); both read the window
now, still in place for a normal record.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class LookalikeStillReads(unittest.TestCase):
    def test_recent_window_spellings(self):
        self.assertEqual(
            f._recent_results({"right": 3, "reps": 4,
                               "recentResults": [0, 1]}),
            [0, 1])
        self.assertEqual(
            f._recent_results(
                {"right": 3, " ｒecentResults": [0]}), [0])
        self.assertEqual(
            f._recent_results(
                {"recent_results": [1, 1],
                 "recentResults": [0, 0, 0]}), [0, 0, 0])
        self.assertEqual(
            f._recent_results({"right": 3, "reps": 4}), [])
        self.assertEqual(
            f._recent_results(
                {"recent_results": [1, 0], "rating": [0]}),
            [1, 0])

    def test_mistake_score_window(self):
        # Longer look-alike window wins, like the phone.
        self.assertGreater(f.mistake_score(
            {"recent_results": [1, 1],
             "recentResults": [0, 0, 0],
             "right": 5, "wrong": 0}), 0)
        self.assertEqual(f.mistake_score(
            {"recent_results": [0],
             "recentResults": [1, 1, 1],
             "right": 5, "wrong": 1}), 0.0)
        # Clean window still scores in place; bool/float
        # spellings score identically.
        self.assertGreater(f.mistake_score(
            {"recent_results": [True, 0.0],
             "right": 1, "wrong": 1}), 0)
        # Unhashable junk entries read as junk, not crash.
        self.assertGreater(f.mistake_score(
            {"recent_results": [[0]],
             "right": 1, "wrong": 4}), 0)
        self.assertGreater(f.mistake_score(
            {"recent_results": [{"x": 1}],
             "right": 1, "wrong": 4}), 0)

    def test_last_wrong_spellings(self):
        self.assertEqual(
            f._last_wrong_text(
                {"last_reviewed": "2026-01-01",
                 "LastWrong": "2026-12-30"}), "2026-12-30")
        self.assertEqual(
            f._last_wrong_text(
                {"last_reviewed": "2026-01-01"}), "")
        self.assertEqual(
            f._last_wrong_text(
                {"last_wrong": "junk",
                 "lastWrong": "2026-12-30"}), "2026-12-30")
        self.assertEqual(
            f._last_wrong_text({"last_wrong": "junk"}),
            "junk")

    def test_due_and_suspended_spellings(self):
        self.assertFalse(f.is_due(
            {"right": 1, "Due": "2999-01-01"}))
        self.assertTrue(f.is_due({"right": 1, "reps": 2}))
        self.assertTrue(f._is_suspended(
            {"right": 1, "Suspended": True}))
        self.assertFalse(f._is_suspended(
            {"right": 1, "reps": 2, "due": "2026-12-31"}))
        self.assertFalse(f._is_suspended(
            {"right": 1, "favorite": True}))


class Wiring(unittest.TestCase):
    def test_canonical_skip_wired(self):
        py = read("flashdrill.py")
        self.assertIn("rec.keys() <= _RECORD_KEY_SET", py)
        self.assertIn('_alias_key_maybe(key, "r")', py)
        self.assertIn('_alias_key_maybe(key, "l")', py)
        self.assertIn('_alias_key_maybe(key, "d")', py)
        js = read("mobile", "app.js")
        self.assertIn("RECORD_KEY_SET.has(key)", js)
        self.assertIn('aliasKeyMaybe(key, "r")', js)
        self.assertIn('aliasKeyMaybe(name, "l")', js)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.607 performance tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertIn(f'app_version: "{version}"',
                      read("mobile", "app.js"))


if __name__ == "__main__":
    unittest.main()
