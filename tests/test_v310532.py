"""v3.10.532: study plan quotas re-checked.

Quotas under 每日新卡 / 每日複習 / new_quota / DailyNew
and a target under 目標日期 / exam_date cleaned to no
plan at all, a plan under 學習計畫 survived as an
unknown key, and typing "30張" in the 每日新卡（張）
box was refused though stored "30張" healed to 30.
Any spelling counts now, phone and desktop; junk
still counts as junk and explicit 0/null still win.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310532StudyPlanQuota(unittest.TestCase):
    def test_alias_quotas_count(self):
        for raw in ({"每日新卡": 30, "每日複習": 40},
                    {"new_quota": 30, "review_quota": 40},
                    {"new_cards": 30, "review_cards": 40},
                    {"DailyNew": 30, "daily-review": 40},
                    {"ｄａｉｌｙ＿ｎｅｗ": 30,
                     "每日複習張數": 40}):
            plan = f.clean_study_plan(raw)
            self.assertEqual(
                (plan["daily_new"], plan["daily_review"]),
                (30, 40), repr(raw))

    def test_alias_target_counts(self):
        for key in ("目標日期", "考試日期", "exam_date",
                    "deadline", "targetDate"):
            plan = f.clean_study_plan({key: "2027-01-01"})
            self.assertEqual(plan["target_date"],
                             "2027-01-01", key)
        # A junk canonical target does not block a twin.
        plan = f.clean_study_plan(
            {"target_date": "junk",
             "目標日期": "2027-01-01"})
        self.assertEqual(plan["target_date"], "2027-01-01")

    def test_junk_canonical_does_not_block_twin(self):
        plan = f.clean_study_plan(
            {"daily_new": "junk", "每日新卡": 30})
        self.assertEqual(plan["daily_new"], 30)
        # Explicit 0 and a good canonical quota still win.
        plan = f.clean_study_plan(
            {"daily_new": 0, "每日新卡": 30})
        self.assertEqual(plan["daily_new"], 0)
        plan = f.clean_study_plan(
            {"daily_new": 35, "每日新卡": 30})
        self.assertEqual(plan["daily_new"], 35)

    def test_plan_under_ui_words_counts(self):
        self.assertEqual(
            f.canonical_settings(
                {"學習計畫": {"每日新卡": 30}}),
            {"study_plan": {"每日新卡": 30}})
        self.assertEqual(
            f.canonical_settings(
                {"study_plan": "junk",
                 "學習計畫": {"daily_new": 30}}),
            {"study_plan": {"daily_new": 30}})
        # Explicit null is a legal clear and wins; a good
        # canonical plan wins over its twin.
        self.assertEqual(
            f.canonical_settings(
                {"study_plan": None,
                 "學習計畫": {"daily_new": 30}}),
            {"study_plan": None})
        self.assertEqual(
            f.canonical_settings(
                {"study_plan": {"daily_new": 35},
                 "學習計畫": {"daily_new": 30}}),
            {"study_plan": {"daily_new": 35}})

    def test_typed_unit_saves(self):
        for value in ("30張", "30 張", "30 cards", "＋３０",
                      "0張"):
            self.assertIsNone(
                f.plan_quota_input_problem(value, 500), value)
        self.assertEqual(
            f.plan_quota_input_problem("501張", 500), "range")
        self.assertEqual(
            f.plan_quota_input_problem("０３０張", 500),
            "invalid")
        self.assertEqual(
            f.plan_quota_input_problem("30abc", 500),
            "invalid")

    def test_junk_still_junk(self):
        self.assertIsNone(f.clean_study_plan({"junk": 30}))
        plan = f.clean_study_plan({"每日新卡": "30.5"})
        self.assertEqual(plan["daily_new"], 10)
        plan = f.clean_study_plan({"每日新卡": [30]})
        self.assertEqual(plan["daily_new"], 10)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
for (const raw of [{"每日新卡": 30, "每日複習": 40},
                   {new_quota: 30, review_quota: 40},
                   {DailyNew: 30, "daily-review": 40}]) {
  const plan = m.cleanStudyPlan(raw);
  if (!plan || plan.daily_new !== 30 ||
      plan.daily_review !== 40)
    throw new Error("alias " + JSON.stringify(raw));
}
if (m.cleanStudyPlan({"目標日期": "2027-01-01"})
      .target_date !== "2027-01-01")
  throw new Error("target alias");
if (m.cleanStudyPlan({daily_new: "junk", "每日新卡": 30})
      .daily_new !== 30) throw new Error("twin");
if (m.cleanStudyPlan({daily_new: 0, "每日新卡": 30})
      .daily_new !== 0) throw new Error("zero wins");
if (m.canonicalSettings({"學習計畫": {daily_new: 30}})
      .study_plan.daily_new !== 30)
  throw new Error("settings alias");
if (m.canonicalSettings(
      {study_plan: "junk", "學習計畫": {daily_new: 30}})
      .study_plan.daily_new !== 30)
  throw new Error("settings twin");
if (m.canonicalSettings(
      {study_plan: null, "學習計畫": {daily_new: 30}})
      .study_plan !== null) throw new Error("null clears");
const healed = m.healState(
  {decks: [{name: "d", cards: []}],
   "學習計畫": {"每日新卡": 33}});
if (!healed.studyPlan || healed.studyPlan.daily_new !== 33)
  throw new Error("state alias");
const healed2 = m.healState(
  {decks: [{name: "d", cards: []}], studyPlan: "junk",
   "學習計畫": {daily_new: 44}});
if (!healed2.studyPlan ||
    healed2.studyPlan.daily_new !== 44)
  throw new Error("state twin");
if (m.planQuotaInputProblem("30張", 500) !== null)
  throw new Error("typed unit");
if (m.planQuotaInputProblem("501張", 500) !== "range")
  throw new Error("typed range");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
