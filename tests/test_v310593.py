"""v3.10.593: copy re-checked, hard cards in plain words.

The terminal statistics report still called hard cards
"Leeches" explained as "wrong >= 4 or ease <= 1.6",
mastered as "reps >= 3 and accuracy >= 80%", and the
--leeches-only help said the same, although the app
dropped that jargon long ago; the study-plan printout
said "1 days left"; an import keeping only the first
card said "only the first 1 were imported"; and the
README said four modes then listed five rows without
naming the home flashcard practice.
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


class PlainTerminalCopy(unittest.TestCase):
    def test_stats_report_plain(self):
        report = f.stats_report([f.Card("q", "a")], {})
        self.assertIn("Hard cards:", report)
        self.assertIn("wrong at least 4 times", report)
        self.assertIn(
            "right at least 3 times and at least 80% right",
            report)
        for jargon in ("Leeches", "ease <=", "reps >=",
                       "accuracy >="):
            self.assertNotIn(jargon, report)

    def test_help_plain(self):
        help_text = f.build_parser().format_help()
        self.assertIn("hard cards", help_text)
        self.assertNotIn("leech cards", help_text)
        self.assertNotIn("ease <=", help_text)

    def test_one_day_left(self):
        core = read("flashdrill.py")
        self.assertIn(
            "_count_noun(info['days_left'], 'day')", core)
        self.assertNotIn("days_left']} days left", core)
        self.assertEqual(f._count_noun(1, "day"), "day")
        self.assertEqual(f._count_noun(2, "day"), "days")
        self.assertEqual(f._count_noun(0, "day"), "days")


class FirstCardWasImported(unittest.TestCase):
    def test_desktop_and_mobile(self):
        self.assertIn(
            ("were imported", "was imported"),
            app._COUNT_COPY_SINGULARS)
        script = (
            "const m=require('./mobile/app.js');"
            "console.log(JSON.stringify(["
            "m.singularizeCountCopy("
            "'only the first {n} were imported',{n:1}),"
            "m.singularizeCountCopy("
            "'only the first {n} were imported',{n:2})]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            "only the first {n} was imported",
            "only the first {n} were imported"])


class ReadmeModes(unittest.TestCase):
    def test_home_practice_named(self):
        readme = read("README.md")
        self.assertIn("Four focused modes", readme)
        self.assertIn(
            "normal flashcard practice on the home screen",
            readme)
        self.assertIn("只有四個專注模式", readme)
        self.assertIn("首頁的一般字卡練習", readme)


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
