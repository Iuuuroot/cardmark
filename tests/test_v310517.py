"""v3.10.517: Mistake book re-checked, a miss written the
way it reads is still a miss.

The recent-answers window written with the words and
marks the book itself shows ("wrong"/"correct", "✗"/"✓",
"錯"/"對", full-width "ｆａｌｓｅ", "1.0"), as one string
("0,1,0", "010", "✗✓✗"), or under a look-alike key
(recentResults) dropped wholesale, so a just-missed card
silently left the mistake book.  Legacy Right/Wrong/Reps
never entered on raw sweeps, LastWrong sorted as junk,
and look-alike suspended stayed in every scope.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class RecentEntryWords(unittest.TestCase):
    def test_words_and_marks_heal(self):
        for word in ("wrong", "missed", "fail", "✗", "✘",
                     "×", "錯", "答錯", "ｆａｌｓｅ", "0.0"):
            self.assertEqual(f._recent_entry(word), 0, word)
        for word in ("correct", "right", "pass", "✓", "✔",
                     "對", "答對", "ｔｒｕｅ", "1.0"):
            self.assertEqual(f._recent_entry(word), 1, word)
        self.assertIsNone(f._recent_entry("maybe"))
        self.assertIsNone(f._recent_entry("inf"))

    def test_word_window_stays_in_book(self):
        self.assertGreater(
            f.mistake_score({"recent_results": ["wrong"]}), 0)
        self.assertGreater(f.mistake_score(
            {"recent_results": ["correct", "✗"]}), 0)
        # Two correct in a row still graduate.
        self.assertEqual(f.mistake_score(
            {"recent_results": ["錯", "對", "對"]}), 0)


class RecentStringWindow(unittest.TestCase):
    def test_string_spellings_parse(self):
        for text in ("0,1,0", "0 1 0", "010", "✗✓✗",
                     "0;1|0", "wrong,correct,wrong"):
            self.assertEqual(f._recent_entries(text),
                             [0, 1, 0], text)
        self.assertEqual(f._recent_entries(""), [])
        self.assertEqual(f._recent_entries("junk"), [])

    def test_string_window_in_book_and_clean(self):
        self.assertGreater(f.mistake_score(
            {"recent_results": "0,1,0"}), 0)
        cleaned = f._clean_record(
            {"recent_results": "0,1,0"})
        self.assertEqual(cleaned["recent_results"],
                         [0, 1, 0])
        # A longer string window beats a stale short list.
        cleaned = f._clean_record(
            {"recent_results": [1],
             "recentResults": "✗✓"})
        self.assertEqual(cleaned["recent_results"], [0, 1])


class LookAlikeKeys(unittest.TestCase):
    def test_recent_results_alias(self):
        self.assertGreater(
            f.mistake_score({"recentResults": [0]}), 0)
        self.assertGreater(f.mistake_score(
            {"ｒｅｃｅｎｔ＿ｒｅｓｕｌｔｓ": [0]}), 0)

    def test_legacy_counters_alias(self):
        self.assertGreater(f.mistake_score(
            {"Right": 0, "Wrong": 3, "Reps": 0}), 0)
        self.assertEqual(f.mistake_score(
            {"Right": 9, "Wrong": 1, "Reps": 5}), 0)

    def test_last_wrong_alias_ranking(self):
        cards = [f.Card("old", "a"), f.Card("new", "b")]
        stats = {
            cards[0].id: {"recent_results": [0],
                          "last_wrong": "2026-12-01"},
            cards[1].id: {"recent_results": [0],
                          "LastWrong": "2026-12-30"},
        }
        got = [c.question
               for c in f.mistake_cards(cards, stats)]
        self.assertEqual(got, ["new", "old"])

    def test_suspended_alias_out_of_book(self):
        cards = [f.Card("q", "a")]
        stats = {cards[0].id: {"recent_results": [0],
                               "Suspended": True}}
        self.assertEqual(f.mistake_cards(cards, stats), [])
        self.assertEqual(
            f.mistake_summary(cards, stats)["mistakes"], 0)


class MobileMirror(unittest.TestCase):
    def test_mobile_same_readings(self):
        code = (
            "const m = require(__APP__);"
            "console.log(JSON.stringify(["
            "m.mistakeScore({recent_results:['wrong']}),"
            "m.mistakeScore({recentResults:[0]}),"
            "m.mistakeScore({recent_results:'0,1,0'}),"
            "m.mistakeScore({Right:0,Wrong:3,Reps:0}),"
            "m.recentEntries('✗✓✗'),"
            "m.recordSuspended({Suspended:true}),"
            "m.lastWrongKey({LastWrong:'2026-12-30'},"
            "'2026-12-31'),"
            "m.mistakeScore({recent_results:['錯','對','對']})"
            "]));"
        ).replace("__APP__",
                  json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertGreater(got[0], 0)
        self.assertGreater(got[1], 0)
        self.assertGreater(got[2], 0)
        self.assertGreater(got[3], 0)
        self.assertEqual(got[4], [0, 1, 0])
        self.assertTrue(got[5])
        self.assertEqual(got[6], "2026-12-30")
        self.assertEqual(got[7], 0)

    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^\d+\.\d+\.\d+$")
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
