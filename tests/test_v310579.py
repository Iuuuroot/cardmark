"""v3.10.579: desktop parity re-checked, the test count
reads the same on phone and desktop.

Typing the question count with full-width digits
("３０") gave 30 questions on desktop but silently
fell back to 20 on the phone, while "30abc" / "30.5"
gave 20 on desktop and 30 on the phone (int() vs
parseInt).  Sprint seconds split the same way, and a
junk question-type list crashed the phone cleaner
while desktop read it as nothing picked.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class TestCountParity(unittest.TestCase):
    def test_plain_integer_spelling(self):
        for value in ("30", "３０", "٣٠", "＋３０",
                      "30題", "30 questions", "3_0",
                      " 30 ", 30, 30.9):
            self.assertEqual(f.clean_test_count(value), 30,
                             value)

    def test_junk_falls_back_both_ends(self):
        for value in ("30abc", "30.5", "1,000", "1e2",
                      "0x10", "", None, True, [], [30], {}):
            self.assertEqual(f.clean_test_count(value), 20,
                             value)

    def test_clamp_unchanged(self):
        self.assertEqual(f.clean_test_count(0), 1)
        self.assertEqual(f.clean_test_count("1_000"), 100)
        self.assertEqual(
            f.clean_test_count("999999999999999999999"), 100)
        self.assertEqual(
            f.clean_test_count("-999999999999999999"), 1)


class SprintSecondsParity(unittest.TestCase):
    def test_plain_integer_spelling(self):
        for value in ("90", "９０", "90秒", "90s",
                      "90 sec", "90 seconds", 90, 90.9):
            self.assertEqual(
                f.clean_sprint_seconds(value), 90, value)

    def test_junk_and_clamp(self):
        for value in ("90abc", "90.5", "90題", "", None,
                      True, []):
            self.assertEqual(
                f.clean_sprint_seconds(value), 60, value)
        self.assertEqual(f.clean_sprint_seconds(1), 15)
        self.assertEqual(f.clean_sprint_seconds(99999), 300)


class TestKindsJunk(unittest.TestCase):
    def test_junk_kinds_nothing_picked(self):
        self.assertEqual(f.clean_test_kinds(123), [])
        self.assertEqual(f.clean_test_kinds([["choice"]]), [])
        self.assertEqual(
            f.clean_test_kinds({"choice": True}), ["choice"])
        self.assertEqual(
            f.clean_test_kinds({"choice", "written"}),
            ["choice", "written"])


class MobileMirror(unittest.TestCase):
    def test_mobile_same_answers(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const vals=['３０','30題','30abc','30.5','3_0',"
            "'1_000',null,true,[],[30],{}];"
            "console.log(JSON.stringify(["
            "vals.map(v=>m.cleanTestCount(v)),"
            "['９０','90秒','90abc','90.5','90題']"
            ".map(v=>m.cleanSprintSeconds(v)),"
            "m.cleanTestKinds(123),"
            "m.cleanTestKinds({choice:true}),"
            "m.cleanTestKinds([['choice']]),"
            "m.cleanTestKinds(new Set(['choice','written']))"
            "]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            [30, 30, 20, 20, 30, 100, 20, 20, 20, 20, 20],
            [90, 90, 60, 60, 60],
            [], ["choice"], [], ["choice", "written"]])

    def test_wiring(self):
        self.assertIn("function plainIntValue(",
                      read("mobile", "app.js"))
        self.assertIn("def _plain_int_value(",
                      read("flashdrill.py"))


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
