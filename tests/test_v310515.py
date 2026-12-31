"""v3.10.515: timed exam re-checked, what you type is
what you get.

On the phone, blank/junk exam fields silently became
20 questions / 10 minutes, 2.9 questions became 2,
20abc became 20 and 9999 minutes became a week-long
exam, while desktop kept the sheet open and explained
the range.  "Available" counted duplicate copies (and,
on desktop, every card in scope buildable or not), so
the sheet promised more questions than the exam could
draw.  Desktop announced the last minute / last
10 seconds up to a second early, the phone score sheet
could pass 100 points, and an endless elapsed time
printed as Infinity hours.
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


class V310515ExamConfig(unittest.TestCase):
    def test_desktop_config(self):
        self.assertEqual(app.parse_exam_config("8", "10", 16),
                         (8, 10.0, False))
        # Full-width / other-script digits are the number.
        self.assertEqual(
            app.parse_exam_config("１６", "１８０", 16),
            (16, 180.0, False))
        self.assertEqual(
            app.parse_exam_config("٢٠", "١٠", 100),
            (20, 10.0, False))
        for count, minutes in (
                ("", "10"), ("2.9", "10"), ("20abc", "10"),
                ("0", "10"), ("17", "10"), ("8", ""),
                ("8", "0"), ("8", "181"), ("8", "9999"),
                ("8", "inf"), (None, None)):
            _c, _m, error = app.parse_exam_config(
                count, minutes, 16)
            self.assertTrue(error, (count, minutes))
        # Junk available heals instead of crashing.
        self.assertTrue(
            app.parse_exam_config("8", "10", None)[2])
        self.assertTrue(app.parse_exam_config(
            "8", "10", float("nan"))[2])

    def test_available_counts_askable_once(self):
        cards = [f.Card("q1", "a1"), f.Card("q1", "a1"),
                 f.Card("q2", "a2"), f.Card("q3", "a3"),
                 f.Card("photo", "")]
        buildable = f.mc_buildable_cards(cards, cards)
        self.assertEqual(
            len({c.id for c in buildable}), 3)
        src = read("flashdrill_app.py")
        self.assertIn("flashdrill.mc_buildable_cards(\n"
                      "                practice", src)
        # No per-card probing against the whole deck.
        start = src[src.index("def _start_exam"):]
        start = start[:start.index("def _exam_tick")]
        self.assertNotIn("make_multiple_choice", start)
        self.assertIn("mc_buildable_cards", start)

    def test_urgency_not_a_second_early(self):
        self.assertIsNone(app.exam_time_warning_key(60.9))
        self.assertEqual(app.exam_time_warning_key(60.0),
                         "exam_warning")
        self.assertEqual(app.exam_time_warning_key(10.9),
                         "exam_warning")
        self.assertEqual(app.exam_time_warning_key(10.0),
                         "exam_critical")
        self.assertFalse(app.exam_urgent(60.9))
        src = read("flashdrill_app.py")
        self.assertIn("exam_time_warning_key(remaining_exact)",
                      src)
        self.assertIn("exam_urgent(remaining_exact)", src)

    def test_mobile_mirror(self):
        code = (
            "const m = require(__APP__);"
            "const cfg = (c, mi, a) =>"
            "  m.parseExamConfig(c, mi, a);"
            "const dup = [{q:'q1',a:'a1'},{q:'q1',a:'a1'},"
            "  {q:'q2',a:'a2'},{q:'q3',a:'a3'},"
            "  {q:'photo',a:''}];"
            "console.log(JSON.stringify(["
            "  cfg('8','10',16), cfg('１６','１８０',16),"
            "  cfg('٢٠','١٠',100), cfg('2_0','1_0',100),"
            "  cfg('','10',16), cfg('2.9','10',16),"
            "  cfg('20abc','10',100), cfg('0','10',16),"
            "  cfg('17','10',16), cfg('8','',16),"
            "  cfg('8','181',16), cfg('8','9999',16),"
            "  cfg('8','inf',16), cfg(null,null,16),"
            "  cfg('8','10',null),"
            "  m.examAvailableCount(dup, dup),"
            "  m.examReport(2,{a:true,b:true,c:true},10,600),"
            "  m.examReport(-1,{},Infinity,null),"
            "  m.examElapsedLabel(Infinity,'zh'),"
            "  m.examElapsedLabel('１２５','zh'),"
            "  m.EXAM_MAX_MINUTES]));"
        ).replace("__APP__",
                  json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        # v3.10.547: errorField rides along (which box
        # is wrong), None when the config is valid.
        self.assertEqual(got[0],
                         {"count": 8, "minutes": 10,
                          "error": False, "errorField": None})
        self.assertEqual(got[1]["count"], 16)
        self.assertEqual(got[1]["minutes"], 180)
        self.assertEqual(got[2]["count"], 20)
        self.assertEqual(got[3]["count"], 20)
        for row in got[4:15]:
            self.assertTrue(row["error"], row)
        self.assertEqual(got[15], 3)
        self.assertEqual(got[16]["score"], 100)
        self.assertEqual(got[16]["answered"], 2)
        self.assertEqual(got[16]["accuracy"], 1)
        self.assertEqual(got[17]["total"], 0)
        self.assertEqual(got[17]["elapsedSeconds"], 0)
        self.assertEqual(got[18], "0 秒")
        self.assertEqual(got[19], "2 分 5 秒")
        self.assertEqual(got[20], 180)
        js = read("mobile", "app.js")
        # Invalid input keeps the sheet open; the hint
        # explains the range instead of a clamped plan.
        self.assertIn('t("examInvalid", { available })', js)
        self.assertIn("Math.min(20, examAvailable)", js)
        self.assertNotIn(
            'parseInt($("exam-count").value) || 20', js)
        self.assertNotIn(
            'parseFloat($("exam-minutes").value) || 10', js)
        html = read("mobile", "index.html")
        self.assertIn('id="exam-minutes" type="number" '
                      'min="1" max="180"', html)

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
