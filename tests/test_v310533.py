"""v3.10.533: FSRS settings re-checked.

The FSRS setup under the words the sheet shows
(排程 / 想記住多少) or as scheduler / retention
survived as unknown keys while FSRS un-chose itself
and retention reset to 90% beside them; the choice
written as its displayed label (依記憶調整 FSRS)
healed back to SM-2, "95%" healed to the default,
a boolean healed to 97%/80%, and typing "90%" in
the percent box was refused.  Any spelling counts
now, phone and desktop; junk still counts as junk
and a good canonical setting still wins.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310533FsrsSettings(unittest.TestCase):
    def test_alias_keys_count(self):
        out = f.canonical_settings(
            {"排程": "fsrs", "想記住多少": "95%",
             "間隔調整": "150%"})
        self.assertEqual(out, {
            "scheduler_algorithm": "fsrs",
            "fsrs_retention": "95%", "fsrs_scale": "150%"})
        out = f.canonical_settings(
            {"scheduler": "fsrs", "retention": 95,
             "scale": 1.5})
        self.assertEqual(out["scheduler_algorithm"], "fsrs")
        self.assertEqual(out["fsrs_retention"], 95)
        self.assertEqual(out["fsrs_scale"], 1.5)
        out = f.canonical_settings(
            {"複習排程": "fsrs", "保留率": 0.95})
        self.assertEqual(out["scheduler_algorithm"], "fsrs")
        self.assertEqual(out["fsrs_retention"], 0.95)

    def test_displayed_label_is_the_choice(self):
        for value in ("依記憶調整 FSRS", "依記憶調整",
                      "Memory-based FSRS", "memory", "ＦＳＲＳ"):
            self.assertEqual(
                f.clean_scheduler_algorithm(value), "fsrs",
                value)
            self.assertTrue(
                f.scheduler_algorithm_setting_ok(value), value)
        for value in ("經典排程 SM-2", "Classic SM-2",
                      "classic", "sm2"):
            self.assertEqual(
                f.clean_scheduler_algorithm(value), "sm2",
                value)
            self.assertTrue(
                f.scheduler_algorithm_setting_ok(value), value)
        for value in ("junk", "fsrs sm2", True, None, 1):
            self.assertFalse(
                f.scheduler_algorithm_setting_ok(value),
                repr(value))

    def test_percent_spellings_count(self):
        for value in ("95%", "９５％", "95 percent", 95,
                      "95", 0.95):
            self.assertEqual(f.clean_retention(value), 0.95,
                             repr(value))
            self.assertTrue(f.retention_setting_ok(value),
                            repr(value))
        for value in ("150%", "x1.5", "1.5x", 1.5):
            self.assertEqual(f.clean_fsrs_scale(value), 1.5,
                             repr(value))
            self.assertTrue(f.fsrs_scale_setting_ok(value),
                            repr(value))

    def test_boolean_is_junk_not_a_percent(self):
        self.assertEqual(f.clean_retention(True), 0.9)
        self.assertEqual(f.clean_retention(False), 0.9)
        self.assertEqual(f.clean_fsrs_scale(True), 1.0)
        self.assertFalse(f.retention_setting_ok(True))
        self.assertFalse(f.fsrs_scale_setting_ok(False))
        self.assertEqual(f.clean_retention("junk"), 0.9)
        self.assertEqual(f.clean_fsrs_scale("junk"), 1.0)

    def test_junk_canonical_does_not_block_twin(self):
        out = f.canonical_settings(
            {"scheduler_algorithm": "junk", "排程": "fsrs",
             "fsrs_retention": True, "想記住多少": "95%",
             "fsrs_scale": "junk", "間隔調整": "150%"})
        self.assertEqual(out["scheduler_algorithm"], "fsrs")
        self.assertEqual(out["fsrs_retention"], "95%")
        self.assertEqual(out["fsrs_scale"], "150%")
        # A good canonical setting still wins.
        out = f.canonical_settings(
            {"scheduler_algorithm": "sm2", "排程": "fsrs",
             "fsrs_retention": 0.85, "想記住多少": "95%"})
        self.assertEqual(out["scheduler_algorithm"], "sm2")
        self.assertEqual(out["fsrs_retention"], 0.85)

    def test_typed_percent_saves(self):
        self.assertIsNone(f.retention_input_problem("90%"))
        self.assertIsNone(f.retention_input_problem("９０％"))
        self.assertEqual(
            f.retention_input_problem("90.5%"), "invalid")
        self.assertEqual(
            f.retention_input_problem("10%"), "range")
        self.assertEqual(
            f.retention_input_problem(""), "empty")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const out = m.canonicalSettings(
  {"排程": "依記憶調整 FSRS", "想記住多少": "95%",
   "間隔調整": "150%"});
if (out.scheduler_algorithm !== "依記憶調整 FSRS" ||
    out.fsrs_retention !== "95%" ||
    out.fsrs_scale !== "150%")
  throw new Error("alias " + JSON.stringify(out));
if (m.cleanSchedulerAlgorithm("依記憶調整") !== "fsrs")
  throw new Error("label");
if (m.cleanSchedulerAlgorithm("經典排程 SM-2") !== "sm2")
  throw new Error("classic label");
if (m.schedulerAlgorithmSettingOk("fsrs sm2"))
  throw new Error("both markers junk");
if (m.cleanRetention("９５％") !== 0.95)
  throw new Error("percent");
if (m.cleanRetention(true) !== 0.9)
  throw new Error("bool junk");
if (m.cleanFsrsScale("150%") !== 1.5)
  throw new Error("scale percent");
if (m.cleanFsrsScale(true) !== 1)
  throw new Error("scale bool junk");
const twin = m.canonicalSettings(
  {scheduler_algorithm: "junk", "排程": "fsrs",
   fsrs_retention: true, "想記住多少": "95%"});
if (twin.scheduler_algorithm !== "fsrs" ||
    twin.fsrs_retention !== "95%")
  throw new Error("twin " + JSON.stringify(twin));
const healed = m.healState(
  {decks: [{name: "d", cards: []}],
   "排程": "fsrs", "想記住多少": "95%"});
if (healed.schedulerAlgorithm !== "fsrs" ||
    healed.fsrsRetention !== 0.95)
  throw new Error("state alias");
const healed2 = m.healState(
  {decks: [{name: "d", cards: []}],
   schedulerAlgorithm: "junk", "排程": "fsrs"});
if (healed2.schedulerAlgorithm !== "fsrs")
  throw new Error("state twin");
if (m.retentionInputProblem("90%") !== null)
  throw new Error("typed percent");
if (m.retentionInputProblem("90.5%") !== "invalid")
  throw new Error("typed invalid");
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
