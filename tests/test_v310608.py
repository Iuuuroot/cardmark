"""v3.10.608: copy re-checked, one card reads as one.

The count itself was singularised, but the rest of the
sentence still spoke in plural beside it: one dropped
share card "was over the limit ... and are not in this
pack", the phone delete confirm asked about "the 1
selected cards" and getting "them all back", one card
left in today's plan said "finish them all", one more
missed exam card said "retry covers them all", the
desktop delete confirm ended "want the cards back" for
one card, and the phone streak read "1 days".
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopSentencesAgree(unittest.TestCase):
    def test_share_dropped(self):
        self.assertIn("1 more card was", app.translate(
            "en", "share_dropped", n=1))
        self.assertIn("and is not in this pack",
                      app.translate("en", "share_dropped", n=1))
        self.assertIn("2 more cards were", app.translate(
            "en", "share_dropped", n=2))
        self.assertIn("and are not in this pack",
                      app.translate("en", "share_dropped", n=2))

    def test_reminder_behind(self):
        one = app.translate("en", "reminder_behind", remaining=1)
        self.assertIn("1 card left", one)
        self.assertIn("finish it all at once", one)
        two = app.translate("en", "reminder_behind", remaining=2)
        self.assertIn("2 cards left", two)
        self.assertIn("finish them all at once", two)

    def test_exam_missed_more(self):
        self.assertIn("retry covers it too", app.translate(
            "en", "exam_missed_more", count=1))
        self.assertIn("retry covers them all", app.translate(
            "en", "exam_missed_more", count=2))

    def test_delete_many_tail_neutral(self):
        for count in (1, 2):
            out = app.translate(
                "en", "delete_many_confirm", count=count)
            self.assertNotIn("want the cards back", out)
            self.assertIn("to keep a copy", out)
        self.assertIn("the 1 selected card?",
                      app.translate("en", "delete_many_confirm",
                                    count=1))


class MobileMirror(unittest.TestCase):
    def test_singularize_sentences(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const cases=["
            "['Delete the {n} selected cards? You can tap Undo "
            "right after to get them all back',1],"
            "['Delete the {n} selected cards? You can tap Undo "
            "right after to get them all back',2],"
            "['{n} more cards were over the limit or damaged "
            "and are not in this pack',1],"
            "[\"{remaining} cards left in today's plan, no need "
            "to finish them all at once\",1],"
            "['and {n} more (retry covers them all)',1]];"
            "console.log(JSON.stringify(cases.map(([t,v])=>{"
            "const vars={};"
            "for(const mm of t.matchAll(/\\{(\\w+)\\}/g))"
            "vars[mm[1]]=v;"
            "return m.singularizeCountCopy(t,vars)"
            ".replace(/\\{(\\w+)\\}/g,(x,n)=>vars[n]);})))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            "Delete the 1 selected card? You can tap Undo "
            "right after to get it back",
            "Delete the 2 selected cards? You can tap Undo "
            "right after to get them all back",
            "1 more card was over the limit or damaged "
            "and is not in this pack",
            "1 card left in today's plan, no need to "
            "finish it all at once",
            "and 1 more (retry covers it too)",
        ])

    def test_streak_day_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn('day: "day"', js)
        self.assertIn(
            'counts.streak === 1 ? "day" : "days"', js)
        self.assertIn(
            'data.streakDays === 1 ? "day" : "days"', js)
        self.assertNotIn('+ " " + t("days")', js)

    def test_mobile_suite(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.608 copy tests OK",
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
