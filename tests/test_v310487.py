"""v3.10.487: Daily goal re-checked, look-alike numbers
are the same goal.

A stored goal in full-width digits read 30 on desktop
(int() accepts Unicode digits) and 20 on the phone
(parseInt does not), while "30abc" read 20 on desktop
and 30 on the phone.  A backup goal written as text
split too: desktop adopted "30.5"/"1e2" through a float
guard and healed them to 20 over the local goal, the
phone dropped every text goal.  Typing full-width
digits in the goal box was refused on both.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CASES = [
    ("30", 30), (" 30 ", 30), ("+30", 30), ("３０", 30),
    ("3_0", 30), ("００３０", 30), (30, 30), (30.9, 30),
    (True, 1), (False, 1), (0, 1), (9999, 500),
    ("9999", 500), ("-5", 1), ("30abc", 20),
    ("30.5", 20), ("1e2", 20), ("0x20", 20),
    ("junk", 20), ("", 20), (None, 20),
    (float("nan"), 20), (float("inf"), 20),
    ("9" * 5000, 500), ("-" + "9" * 5000, 1),
]


class V310487DailyGoal(unittest.TestCase):
    def test_stored_goal_heals_one_way(self):
        for value, want in CASES:
            self.assertEqual(
                f.clean_daily_goal(value), want, repr(value))

    def test_backup_goal_adoption(self):
        for value in (30, 30.9, "30", " 30 ", "+30",
                      "３０", "3_0"):
            self.assertTrue(
                f.daily_goal_setting_ok(value), repr(value))
        for value in ("30.5", "1e2", "30abc", "junk", "",
                      None, True, False, float("nan"),
                      float("inf"), [], {}):
            self.assertFalse(
                f.daily_goal_setting_ok(value), repr(value))
        # Desktop restore uses the same guard; the old
        # float guard let "30.5" in to heal to 20.
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.daily_goal_setting_ok(",
                      app)
        self.assertNotIn(
            'for _key in ("fsrs_retention", "fsrs_scale",\n'
            '                             "daily_goal"):',
            app)

    def test_typed_fullwidth_digits_save(self):
        self.assertIsNone(f.daily_goal_input_problem("３０"))
        self.assertIsNone(f.daily_goal_input_problem(" +３０ "))
        self.assertEqual(
            f.daily_goal_input_problem("０２０"), "invalid")
        self.assertEqual(
            f.daily_goal_input_problem("５０１"), "range")
        self.assertIsNone(f.retention_input_problem("９０"))

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("function dailyGoalValue", js)
        self.assertIn("dailyGoalSettingOk(settings.daily_goal)",
                      js)
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const cases = [["30",30],[" 30 ",30],["+30",30],
  ["３０",30],["3_0",30],["００３０",30],[30,30],
  [30.9,30],[true,1],[false,1],[0,1],[9999,500],
  ["9999",500],["-5",1],["30abc",20],["30.5",20],
  ["1e2",20],["0x20",20],["junk",20],["",20],
  [null,20],[NaN,20],[Infinity,20],
  ["9".repeat(5000),500],["-"+"9".repeat(5000),1]];
for (const [v, want] of cases) {
  const got = m.cleanDailyGoal(v);
  if (got !== want) throw new Error(
    JSON.stringify(v) + " -> " + got + " want " + want);
}
for (const v of [30, 30.9, "30", "３０", "3_0"])
  if (!m.dailyGoalSettingOk(v)) throw new Error("ok " + v);
for (const v of ["30.5","1e2","30abc","junk","",null,
                 true,false,NaN,Infinity,[],{}])
  if (m.dailyGoalSettingOk(v)) throw new Error("bad " + v);
if (m.goalInputProblem("３０") !== null)
  throw new Error("typed fullwidth");
if (m.goalInputProblem("０２０") !== "invalid")
  throw new Error("typed leading zero");
if (m.retentionInputProblem("９０") !== null)
  throw new Error("typed retention fullwidth");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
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
