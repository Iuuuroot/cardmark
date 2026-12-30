"""v3.10.484: Scheduling re-checked, practising ahead
does not push a card away.

Not-yet-due cards show in all/missed/favourite practice,
and every early passing grade used to move the schedule:
SM-2 multiplied the interval daily (6 -> 15 -> 38 -> 95),
vanishing the card for months after a week of early
practice, and FSRS pushed the due day out daily so the
card never came due.  A passing grade before the due
day counts as practice only now; Again still resets,
and the due-day review sees the full elapsed gap.
Grade previews say when the card really returns.
"""
import json
import pathlib
import subprocess
import unittest
from datetime import date, timedelta

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAY = date(2026, 1, 1)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310484EarlyPractice(unittest.TestCase):
    def test_sm2_early_goods_do_not_multiply(self):
        rec = {}
        today = DAY
        for _ in range(7):
            f.schedule_update(rec, 3, today, "sm2")
            today += timedelta(days=1)
        # Two scheduled steps (1d, then 6d), then five
        # early Goods that only counted as practice.
        self.assertEqual(rec["interval"], 6)
        self.assertEqual(rec["due"], "2026-01-08")
        self.assertEqual(rec["reps"], 2)
        self.assertEqual(rec["right"], 7)
        self.assertEqual(rec["ease"], 2.5)
        self.assertEqual(rec["last_reviewed"], "2026-01-02")
        # The due-day review progresses normally.
        f.schedule_update(rec, 3, date(2026, 1, 8), "sm2")
        self.assertEqual(rec["interval"], 15)
        self.assertEqual(rec["due"], "2026-01-23")

    def test_fsrs_early_goods_keep_due_and_log(self):
        rec = {}
        today = DAY
        for _ in range(7):
            f.schedule_update(rec, 3, today, "fsrs")
            today += timedelta(days=1)
        self.assertEqual(rec["interval"], 15)
        self.assertEqual(rec["due"], "2026-01-20")
        self.assertEqual(rec["reps"], 2)
        self.assertEqual(rec["last_reviewed"], "2026-01-05")
        # One optimizer sample per scheduled review, with
        # the full elapsed gap — early practice logs none.
        self.assertEqual(
            [entry[0] for entry in rec["fsrs_log"]], [4])

    def test_early_again_still_resets(self):
        for algo in ("sm2", "fsrs"):
            rec = {"right": 5, "wrong": 0, "reps": 3,
                   "interval": 16, "ease": 2.5,
                   "due": "2026-01-20",
                   "last_reviewed": "2026-01-04",
                   "fsrs_stability": 16.0,
                   "fsrs_difficulty": 5.0}
            f.schedule_update(rec, 1, date(2026, 1, 10), algo)
            self.assertEqual(rec["interval"], 1, algo)
            self.assertEqual(rec["due"], "2026-01-11", algo)
            self.assertEqual(rec["reps"], 0, algo)
            self.assertEqual(
                rec["last_reviewed"], "2026-01-10", algo)

    def test_missing_due_heals_from_last_plus_interval(self):
        rec = {"right": 5, "wrong": 0, "reps": 3,
               "interval": 16, "ease": 2.5, "due": "junk",
               "last_reviewed": "2026-01-04"}
        f.schedule_update(rec, 4, date(2026, 1, 10), "sm2")
        self.assertEqual(rec["due"], "2026-01-20")
        self.assertEqual(rec["interval"], 16)
        self.assertEqual(rec["ease"], 2.5)
        # A junk huge interval heals at the 100-year cap,
        # never an overflow / NaN due day.
        rec = {"right": 5, "wrong": 0, "reps": 3,
               "interval": 10 ** 30, "ease": 2.5, "due": None,
               "last_reviewed": "2026-01-04"}
        f.schedule_update(rec, 4, date(2026, 1, 10), "sm2")
        self.assertEqual(
            rec["due"],
            (date(2026, 1, 4) + timedelta(days=36500))
            .isoformat())
        self.assertEqual(rec["interval"], 36500)

    def test_preview_says_when_it_really_returns(self):
        rec = {"right": 5, "wrong": 0, "reps": 2,
               "interval": 6, "ease": 2.5,
               "due": "2026-01-08",
               "last_reviewed": "2026-01-02"}
        early = date(2026, 1, 7)
        self.assertEqual(
            [f.preview_interval(rec, g, early, "sm2")
             for g in (1, 2, 3, 4)], [1, 1, 1, 1])
        self.assertEqual(f.days_until_due(rec, early), 1)
        self.assertEqual(
            f.next_review_label(
                f.days_until_due(rec, early)), "明天")
        # On the due day the preview grows again.
        self.assertGreater(
            f.preview_interval(rec, 3, date(2026, 1, 8), "sm2"), 6)

    def test_new_card_with_future_junk_due_still_schedules(self):
        rec = {"due": "2027-01-01"}
        f.schedule_update(rec, 3, DAY, "sm2")
        self.assertEqual(rec["interval"], 1)
        self.assertEqual(rec["due"], "2026-01-02")

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const out = [];"
            "for (const algo of ['sm2', 'fsrs']) {"
            "  const rec = {}; const d = new Date(2026, 0, 1, 12);"
            "  for (let i = 0; i < 7; i++) {"
            "    m.scheduleUpdate(rec, 3, d, algo, 0.9, 1);"
            "    d.setDate(d.getDate() + 1); }"
            "  out.push([rec.interval, rec.due, rec.reps,"
            "            rec.last_reviewed,"
            "            (rec.fsrs_log || []).map(e => e[0])]); }"
            "const tomorrow = new Date();"
            "tomorrow.setDate(tomorrow.getDate() + 1);"
            "const early = { right: 5, wrong: 0, reps: 2,"
            "  interval: 6, ease: 2.5,"
            "  due: m.localDayKey(tomorrow),"
            "  last_reviewed: '2026-01-02' };"
            "out.push([1, 2, 3, 4].map(g =>"
            "  m.previewInterval(early, g, 'sm2', 0.9, 1)));"
            "out.push(m.daysUntilDue("
            "  { interval: 6, due: '2999-01-08' },"
            "  new Date(2999, 0, 7, 12)));"
            "console.log(JSON.stringify(out));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(
            json.loads(out.stdout),
            [[6, "2026-01-08", 2, "2026-01-02", []],
             [15, "2026-01-20", 2, "2026-01-05", [4]],
             [1, 1, 1, 1], 1])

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
