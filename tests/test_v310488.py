"""v3.10.488: Study plan re-checked, look-alike quotas
and dates are the same plan.

A quota written with full-width digits read 30 on
desktop (int() accepts Unicode digits) and the 10/50
default on the phone (parseInt does not), while
"30abc" read the default on desktop and 30 on the
phone and "1e2" read 1.  A camelCase plan
(dailyNew/targetDate) was active on the phone and no
plan at all on desktop, a junk target_date blocked a
good targetDate, a full-width target date healed to
no target, and a junk study_plan in a backup adopted
on desktop and wiped the local plan while the phone
kept it.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310488StudyPlan(unittest.TestCase):
    def test_quota_spellings_heal_one_way(self):
        cases = [("30", 30), (" 30 ", 30), ("+30", 30),
                 ("３０", 30), ("3_0", 30), (30, 30),
                 (30.9, 30), (0, 0), (-5, 0), (9999, 500),
                 ("30abc", 10), ("30.5", 10), ("1e2", 10),
                 ("0x20", 10), ("junk", 10), ("", 10),
                 (None, 10), (True, 10), ([30], 10),
                 (float("nan"), 10), (float("inf"), 10),
                 ("9" * 5000, 500)]
        for value, want in cases:
            plan = f.clean_study_plan({"daily_new": value})
            self.assertEqual(plan["daily_new"], want,
                             repr(value))

    def test_camel_case_plan_counts_on_desktop(self):
        plan = f.clean_study_plan(
            {"dailyNew": 30, "dailyReview": 40})
        self.assertEqual(
            (plan["daily_new"], plan["daily_review"]),
            (30, 40))
        plan = f.clean_study_plan(
            {"targetDate": "2027-01-01"})
        self.assertEqual(plan["target_date"], "2027-01-01")
        # First usable spelling wins; explicit 0 stays 0.
        plan = f.clean_study_plan(
            {"daily_new": "junk", "dailyNew": 30})
        self.assertEqual(plan["daily_new"], 30)
        plan = f.clean_study_plan(
            {"daily_new": 0, "dailyNew": 30})
        self.assertEqual(plan["daily_new"], 0)

    def test_target_date_spellings(self):
        for raw in ({"target_date": "２０２７-０１-０１"},
                    {"target_date": 20270101},
                    {"target_date": "junk",
                     "targetDate": "2027-01-01"}):
            plan = f.clean_study_plan(raw)
            self.assertEqual(plan["target_date"],
                             "2027-01-01", repr(raw))
        # Containers/bools are not dates.
        self.assertIsNone(f.clean_study_plan(
            {"target_date": ["2027-01-01"]}))
        self.assertIsNone(f.clean_study_plan(
            {"target_date": True}))

    def test_typed_fullwidth_quota_saves(self):
        self.assertIsNone(f.plan_quota_input_problem(
            "３０", f.PLAN_MAX_NEW))
        self.assertEqual(f.plan_quota_input_problem(
            "０３０", f.PLAN_MAX_NEW), "invalid")

    def test_junk_backup_plan_keeps_local(self):
        # Desktop restore drops a non-object study_plan
        # like the phone; null stays a legal clear.
        app = read("flashdrill_app.py")
        self.assertIn('present.discard("study_plan")', app)

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("function planField", js)
        self.assertIn("function planTarget", js)
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const cases = [["30",30],[" 30 ",30],["+30",30],
  ["３０",30],["3_0",30],[30,30],[30.9,30],[0,0],
  [-5,0],[9999,500],["30abc",10],["30.5",10],
  ["1e2",10],["0x20",10],["junk",10],["",10],
  [null,10],[true,10],[[30],10],[NaN,10],
  [Infinity,10],["9".repeat(5000),500]];
for (const [v, want] of cases) {
  const got = m.cleanStudyPlan({daily_new: v}).daily_new;
  if (got !== want) throw new Error(
    JSON.stringify(v) + " -> " + got + " want " + want);
}
const plan = m.cleanStudyPlan(
  {dailyNew: 30, dailyReview: 40});
if (plan.daily_new !== 30 || plan.daily_review !== 40)
  throw new Error("camel quotas");
if (m.cleanStudyPlan({target_date: 20270101})
      .target_date !== "2027-01-01")
  throw new Error("numeric target");
if (m.cleanStudyPlan({target_date: true}) !== null)
  throw new Error("bool target");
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
