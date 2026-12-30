"""v3.10.489: Achievement badges re-checked, look-alike
day spellings are one day.

Two spellings of one day ("2026-12-31" plus
"20261231") summed twice in the badge answer count —
600 reviews unlocked the 1,000-answer badge — while
the cleaned lifetime total beside it read 600; a
compact or datetime day key alone counted for badges
yet dropped out of that total (it sorted after the
ISO today string), and a streak recorded under those
keys read as broken.  The match best also healed
differently: full-width "２５" unlocked on desktop
only, "0x10" / [25] on the phone only.
"""
import pathlib
import subprocess
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def badge(daily, badge_id, best=None):
    return next(b for b in f.achievement_badges(
        [], {}, daily, best, TODAY) if b["id"] == badge_id)


class V310489Badges(unittest.TestCase):
    def test_two_spellings_of_one_day_count_once(self):
        daily = {"2026-12-31": {"reviewed": 600,
                                "correct": 600},
                 "20261231": {"reviewed": 600,
                              "correct": 0}}
        top = badge(daily, "answers_1000")
        self.assertEqual(top["current"], 600)
        self.assertFalse(top["unlocked"])
        # Stronger spelling wins, per field.
        daily["20261231"] = {"reviewed": 700, "correct": 0}
        self.assertEqual(
            badge(daily, "answers_1000")["current"], 700)

    def test_lookalike_day_counts_in_total_and_badges(self):
        for key in ("20261231", "2026-12-31T10:00:00",
                    " 2026-12-31 "):
            daily = {key: {"reviewed": 600, "correct": 1}}
            self.assertEqual(
                badge(daily, "answers_1000")["current"],
                600, key)
            self.assertEqual(
                f.statistics_page_data(
                    [], {}, daily, today=TODAY)
                ["total_reviewed"], 600, key)
        # Future look-alike days still have not happened.
        daily = {"20270101": {"reviewed": 1000}}
        self.assertEqual(
            badge(daily, "answers_1000")["current"], 0)
        self.assertEqual(
            f.statistics_page_data([], {}, daily,
                                   today=TODAY)
            ["total_reviewed"], 0)

    def test_streak_under_lookalike_keys(self):
        daily = {"20261229": {"reviewed": 1},
                 "2026-12-30T09:00:00": {"reviewed": 1},
                 "20261231": {"reviewed": 1}}
        self.assertEqual(
            f.study_streak_days(daily, TODAY), 3)
        self.assertTrue(badge(daily, "streak_3")["unlocked"])

    def test_match_best_heals_one_way(self):
        for value, unlocked in (("２５", True), ("25", True),
                                (25.0, True), ("0x10", False),
                                ([25], False), (True, False),
                                ("25abc", False),
                                (float("inf"), False),
                                (0, False), (-5, False)):
            self.assertEqual(
                badge({}, "match_30", value)["unlocked"],
                unlocked, repr(value))

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("cleanedDaily", js)
        self.assertIn("parsePyNumber(matchBestSeconds)", js)
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const today = new Date(2026, 11, 31);
const dup = {"2026-12-31": {reviewed: 600, correct: 600},
             "20261231": {reviewed: 600, correct: 0}};
const top = m.achievementBadges([], {}, dup, null, today)
  .find((b) => b.id === "answers_1000");
if (top.current !== 600 || top.unlocked)
  throw new Error("dup day " + top.current);
for (const key of ["20261231", "2026-12-31T10:00:00"]) {
  const daily = {[key]: {reviewed: 600, correct: 1}};
  const cur = m.achievementBadges([], {}, daily, null, today)
    .find((b) => b.id === "answers_1000").current;
  const total = m.statsSummary([], {}, daily, 20, today)
    .totalReviewed;
  if (cur !== 600 || total !== 600)
    throw new Error(key + " " + cur + "/" + total);
}
const streakDaily = {"20261229": {reviewed: 1},
  "2026-12-30T09:00:00": {reviewed: 1},
  "20261231": {reviewed: 1}};
if (m.streakDays(streakDaily, today) !== 3)
  throw new Error("streak");
for (const [v, want] of [["２５", true], ["25", true],
    [25.0, true], ["0x10", false], [[25], false],
    [true, false], ["25abc", false], [Infinity, false],
    [0, false], [-5, false]]) {
  const got = m.achievementBadges([], {}, {}, v, today)
    .find((b) => b.id === "match_30").unlocked;
  if (got !== want) throw new Error(
    JSON.stringify(v) + " -> " + got);
}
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
