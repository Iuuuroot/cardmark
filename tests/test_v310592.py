"""v3.10.592: performance re-checked, the deck list
indexes progress once and plain tags/cells skip the
full clean.

Opening the deck sheet summarised every deck and each
summary re-indexed every stats key for look-alike
spellings (20 decks x 10,000 records, ~90ms locally);
the statistics page built the same index twice; a zero
counter / missing due folded every unknown field name
("favorite") on every sweep; CSV export substituted
line separators and fully cleaned every tag although
almost none can change.  One shared index, a
first-letter prefilter and plain fast paths now, with
identical results.
"""
import json
import pathlib
import subprocess
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class AliasPrefilter(unittest.TestCase):
    def test_zero_counter_still_reads_lookalikes(self):
        self.assertEqual(f._record_count(
            {"wrong": 0, "Wrong": 4, "favorite": True},
            "wrong"), 4)
        self.assertEqual(f._record_count(
            {"wrong": 0, " ｗrong": 4}, "wrong"), 4)
        self.assertEqual(f._record_count(
            {"wrong": 0, "_wrong": 4}, "wrong"), 4)
        self.assertEqual(f._record_count(
            {"right": 0, "ＲＩＧＨＴ": 3}, "right"), 3)
        self.assertEqual(f._record_count(
            {"wrong": 0, "favorite": True}, "wrong"), 0)
        self.assertEqual(f._raw_counts(
            {"right": 0, "Right": 2, "wrong": 0,
             "favorite": True}), (2, 0))

    def test_missing_day_still_reads_lookalikes(self):
        self.assertEqual(
            f._record_day({"favorite": True,
                           "Due": "2027-01-02"}, "due"),
            date(2027, 1, 2))
        self.assertEqual(
            f._record_day({"LastReviewed": "2026-12-30"},
                          "last_reviewed", "last"),
            date(2026, 12, 30))
        self.assertIsNone(
            f._record_day({"favorite": True}, "due"))

    def test_prefilter_rejects_only_plain_wrong_initial(self):
        self.assertFalse(f._alias_key_maybe("favorite", "w"))
        self.assertTrue(f._alias_key_maybe("Wrong", "w"))
        self.assertTrue(f._alias_key_maybe(" ｗrong", "w"))
        self.assertTrue(f._alias_key_maybe("_wrong", "w"))
        self.assertFalse(f._alias_key_maybe("", "w"))
        self.assertFalse(f._alias_key_maybe(None, "w"))


class SharedAliasIndex(unittest.TestCase):
    def test_statistics_same_answers(self):
        cards = [f.Card("apple", "蘋果"),
                 f.Card("banana", "香蕉")]
        stats = {cards[0].id.upper(): {
            "right": 3, "wrong": 0, "reps": 3,
            "due": "2027-01-02",
            "last_reviewed": "2026-12-30"}}
        data = f.statistics_page_data(
            cards, stats, {}, today=date(2026, 12, 31))
        self.assertEqual(data["right"], 3)
        self.assertEqual(data["forecast"][2]["due"], 1)
        # A passed index (and a passed None) are honoured.
        alias = f._alias_stats_index(stats)
        self.assertEqual(
            f.dashboard_stats(cards, stats,
                              today=date(2026, 12, 31),
                              _alias_stats=alias)["right"], 3)
        self.assertEqual(
            f.due_forecast(cards, {},
                           today=date(2026, 12, 31),
                           _alias_stats=None)[0]["due"], 0)


class PlainTagAndCell(unittest.TestCase):
    def test_plain_tags_are_themselves(self):
        for tag in ("math", "node.js", "c++", "a/b",
                    "well-known", "_x", "t7", "a//b"):
            self.assertIsNotNone(f._PLAIN_TAG_RE.match(tag))
            self.assertEqual(f._clean_tag_name(tag), tag)

    def test_lookalike_tags_still_clean(self):
        cases = {"Math": "math", "ＭＡＴＨ": "math",
                 "-math-": "math", "#math": "math",
                 " math ": "math", "straße": "strasse",
                 "my  tag": "my tag", "a-": "a", "-a": "a"}
        for raw, want in cases.items():
            self.assertEqual(f._clean_tag_name(raw), want, raw)

    def test_csv_cells_same_answers(self):
        cases = {"plain": "plain", "a\rb": "a\nb",
                 "a\r\nb": "a\nb", "a\nb": "a\nb",
                 "a\u2028b": "a\nb", "a\x85b": "a\nb",
                 "=SUM(A1)": "'=SUM(A1)", "-5": "-5",
                 "word 意義": "word 意義"}
        for raw, want in cases.items():
            self.assertEqual(f._csv_escape_cell(raw), want, raw)


class MobileMirror(unittest.TestCase):
    def test_mobile_same_answers(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const cards=[{q:'apple',a:'x',tags:['math']},"
            "{q:'banana',a:'y',tags:[]}];"
            "const stats={};"
            "stats[m.cardId(cards[0]).toUpperCase()]="
            "{right:3,wrong:0,reps:3,due:'2999-01-02'};"
            "const alias=m.aliasStatsIndex(stats);"
            "const deck={name:'D',cards};"
            "console.log(JSON.stringify({"
            "own:m.deckSummary(deck,stats),"
            "shared:m.deckSummary(deck,stats,alias),"
            "none:m.deckSummary(deck,{},null),"
            "mastery:m.masterySummary(cards,stats,alias),"
            "wrong:m.recordCount({wrong:0,Wrong:4,"
            "favorite:true},'wrong'),"
            "maybe:[m.aliasKeyMaybe('favorite','w'),"
            "m.aliasKeyMaybe('Wrong','w'),"
            "m.aliasKeyMaybe('_wrong','w')],"
            "tags:['math','node.js','Math','ＭＡＴＨ',"
            "'-math-'].map((t)=>m.cleanTagName(t)),"
            "cells:['plain','a\\u2028b','=SUM(A1)']"
            ".map((t)=>m.csvEscapeCell(t))}))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        got = json.loads(out.stdout)
        self.assertEqual(got["own"], got["shared"])
        self.assertEqual(got["shared"]["mastery"]["mastered"], 1)
        self.assertEqual(got["none"]["cards"], 2)
        self.assertEqual(got["mastery"]["mastered"], 1)
        self.assertEqual(got["wrong"], 4)
        self.assertEqual(got["maybe"], [False, True, True])
        self.assertEqual(
            got["tags"],
            ["math", "node.js", "math", "math", "math"])
        self.assertEqual(
            got["cells"], ["plain", "a\nb", "'=SUM(A1)"])

    def test_wiring(self):
        app = read("mobile", "app.js")
        self.assertIn("function deckSummary(deck, stats, aliasStats)",
                      app)
        self.assertIn("sharedAlias()", app)
        self.assertIn(
            "deckSummary(deck, state.stats, aliasStats)", app)
        self.assertIn("function aliasKeyMaybe(key, initials)", app)
        core = read("flashdrill.py")
        self.assertIn("def _alias_key_maybe(key, initials", core)
        self.assertIn("_alias_stats=alias_stats", core)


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
