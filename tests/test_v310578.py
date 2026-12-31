"""v3.10.578: copy re-checked, two cards read as two
cards and one file contains.

Only the singular side read its count: two plain cards,
files and image references still showed as "2 card(s)",
"2 file(s)" and "2 image reference(s)" on phone and
desktop, "Loaded 1 file, but they contain no cards"
kept the plural verb, the auto hint said
"1 characters", and the terminal printed a "1 day(s)"
streak, "Next review in 1 day(s)" and help for
"Markdown deck file(s) or directorie(s)".
"""
import json
import pathlib
import re
import subprocess
import unittest
from datetime import date

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class PluralBracketedCopy(unittest.TestCase):
    def test_desktop_plural_reads_as_plural(self):
        self.assertEqual(
            app.translate("en", "loaded", cards=2, files=1),
            "Loaded 2 cards from 1 file")
        self.assertEqual(
            app.translate("en", "loaded", cards=1, files=2),
            "Loaded 1 card from 2 files")
        self.assertIn(
            "2 image references",
            app.translate("en", "share_current", name="x",
                          count=2, images=2))
        self.assertIn(
            "2 covers (hidden until you flip it); they are",
            app.translate("en", "edit_occ_kept", n=2))
        self.assertIn(
            "3 cards were too long",
            app.translate("en", "share_truncated", n=3))

    def test_empty_deck_verb_agrees(self):
        self.assertIn(
            "Loaded 1 file, but it contains",
            app.translate("en", "empty_deck", files=1))
        self.assertIn(
            "Loaded 2 files, but they contain",
            app.translate("en", "empty_deck", files=2))

    def test_no_bracketed_copy_left(self):
        for key, template in app.STRINGS["en"].items():
            names = set(re.findall(r"\{(\w+)\}", template))
            for value in (1, 2):
                out = app.translate(
                    "en", key, **{n: value for n in names})
                self.assertNotIn("(s)", out, (key, value, out))


class DirectCopy(unittest.TestCase):
    def test_hint_one_character(self):
        self.assertEqual(
            f.hint_for(f.Card("q", "a"), language="en"),
            "1 character")
        self.assertIn(
            "2 characters",
            f.hint_for(f.Card("q", "ab"), language="en"))

    def test_streak_and_next_review_days(self):
        daily = {"2026-12-31": {"reviewed": 1, "right": 1,
                                "wrong": 0}}
        report = f.stats_report([], {}, daily=daily,
                                today=date(2026, 12, 31))
        self.assertIn("Study streak:   1 day（", report)
        lines = []
        answers = iter(["", "3"])
        f.run_drill([f.Card("q", "a")], {},
                    input_fn=lambda prompt="": next(answers),
                    print_fn=lines.append)
        joined = "\n".join(lines)
        self.assertIn("Next review in 1 day ", joined)
        self.assertNotIn("day(s)", joined)

    def test_cli_help_plain(self):
        help_text = f.build_parser().format_help()
        self.assertIn("Markdown deck files or folders",
                      help_text)
        self.assertNotIn("directorie(s)", help_text)
        self.assertNotIn("file(s)", help_text)


class MobileMirror(unittest.TestCase):
    def test_mobile_same_answers(self):
        script = (
            "const m=require('./mobile/app.js');"
            "console.log(JSON.stringify(["
            "m.singularizeCountCopy("
            "'Loaded {cards} card(s) from {files} file(s)',"
            "{cards:2,files:1}),"
            "m.singularizeCountCopy("
            "'Loaded {files} file(s), but they contain',"
            "{files:1}),"
            "m.singularizeCountCopy("
            "'{n} card(s) found ({s} line(s) skipped)',"
            "{n:2,s:3}),"
            "m.hintFor({q:'q',a:'a',tags:[]},'en')]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            "Loaded {cards} cards from {files} file",
            "Loaded {files} file, but it contains",
            "{n} cards found ({s} lines skipped)",
            "1 character"])

    def test_wiring(self):
        self.assertIn("const COUNT_COPY_PLURALS =",
                      read("mobile", "app.js"))
        self.assertIn("_COUNT_COPY_PLURALS",
                      read("flashdrill_app.py"))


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
