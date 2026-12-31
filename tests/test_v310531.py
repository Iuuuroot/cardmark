"""v3.10.531: daily goal re-checked.

The goal under 每日目標 / daily_target / goal / target
survived as an unknown key while the goal reset beside
it, and "30張" / {cards: 30} / [30] restored as junk
healing to 20 over the local goal. Any spelling counts
now, phone and desktop; junk still counts as junk.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310531DailyGoal(unittest.TestCase):
    def test_alias_keys_count(self):
        for key in ("每日目標", "每日目標張數", "今日目標",
                    "daily_target", "dailyTarget", "goal",
                    "target", "DailyGoal"):
            self.assertEqual(
                f.canonical_settings({key: 30}),
                {"daily_goal": 30}, key)

    def test_junk_canonical_does_not_block_twin(self):
        self.assertEqual(
            f.canonical_settings(
                {"daily_goal": "junk", "每日目標": 40}),
            {"daily_goal": 40})
        # A good canonical goal still wins.
        self.assertEqual(
            f.canonical_settings(
                {"daily_goal": 35, "每日目標": 40}),
            {"daily_goal": 35})

    def test_value_shapes_count(self):
        for value in ("30張", "30 張", "30 cards",
                      "30 card", "＋３０", {"cards": 30},
                      {"張數": "30"}, [30], ["30張"]):
            self.assertEqual(f.clean_daily_goal(value), 30,
                             repr(value))
            self.assertTrue(
                f.daily_goal_setting_ok(value), repr(value))

    def test_junk_still_junk(self):
        for value in ("30.5", "30abc", "1e2", "", None,
                      [], {}, [30, 40], {"junk": 30},
                      True, False):
            self.assertFalse(
                f.daily_goal_setting_ok(value), repr(value))
        self.assertEqual(f.clean_daily_goal("30.5"), 20)

    def test_typed_unit_saves(self):
        self.assertIsNone(f.daily_goal_input_problem("30張"))
        self.assertIsNone(
            f.daily_goal_input_problem("30 cards"))
        self.assertIsNone(f.daily_goal_input_problem("＋３０"))
        self.assertEqual(
            f.daily_goal_input_problem("501張"), "range")
        self.assertEqual(
            f.daily_goal_input_problem("０２０張"), "invalid")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
for (const v of ["30張", "30 cards", "＋３０",
                 {cards: 30}, {"張數": "30"}, [30]])
  if (m.cleanDailyGoal(v) !== 30 ||
      !m.dailyGoalSettingOk(v))
    throw new Error("shape " + JSON.stringify(v));
for (const v of ["30.5", "30abc", [], {}, [30, 40],
                 {junk: 30}, true])
  if (m.dailyGoalSettingOk(v))
    throw new Error("junk " + JSON.stringify(v));
for (const key of ["每日目標", "每日目標張數", "今日目標",
                   "daily_target", "goal", "target"])
  if (m.canonicalSettings({[key]: 30}).daily_goal !== 30)
    throw new Error("alias " + key);
if (m.canonicalSettings(
      {daily_goal: "junk", "每日目標": 40})
      .daily_goal !== 40) throw new Error("twin");
if (m.canonicalSettings(
      {daily_goal: 35, "每日目標": 40})
      .daily_goal !== 35) throw new Error("canon wins");
const healed = m.healState(
  {decks: [{name: "d", cards: []}], "每日目標": 33});
if (healed.dailyGoal !== 33) throw new Error("state");
const healed2 = m.healState(
  {decks: [{name: "d", cards: []}],
   dailyGoal: "junk", "每日目標": 44});
if (healed2.dailyGoal !== 44) throw new Error("state twin");
if (m.goalInputProblem("30張") !== null)
  throw new Error("typed unit");
if (m.goalInputProblem("501張") !== "range")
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
