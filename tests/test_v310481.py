"""v3.10.481: timed exam re-checked, time up means time up.

Desktop: finish() after the limit cleared the expired flag,
so a 10-minute exam handed in an hour late reported 60
minutes used and expired=False.  An answer tapped before
the limit whose feedback pause crossed it graded progress
yet dropped out of the exam score (the phone counted it).
Phone: an answer tapped after the limit (timer throttled
in the background) still counted at hand-in, and the
report rounded 59.6s up to a minute not reached yet.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(n=3):
    return [f.Card("q%d" % i, "a%d" % i) for i in range(n)]


class V310481Exam(unittest.TestCase):
    def test_late_finish_stays_expired_and_capped(self):
        deck = cards()
        now = [0.0]
        exam = f.ExamSession(deck, minutes=10,
                             clock=lambda: now[0])
        self.assertTrue(exam.answer(deck[0], True))
        now[0] = 3600.0  # slept an hour past the limit
        report = exam.finish()
        self.assertTrue(report["expired"])
        self.assertTrue(exam.expired)
        self.assertEqual(report["elapsed_seconds"], 600.0)
        self.assertEqual(report["elapsed_text"], "10m 00s")
        self.assertEqual(report["remaining_seconds"], 0.0)
        self.assertEqual(report["correct"], 1)

    def test_early_finish_is_not_expired_later(self):
        deck = cards(1)
        now = [0.0]
        exam = f.ExamSession(deck, minutes=10,
                             clock=lambda: now[0])
        now[0] = 95.0
        self.assertTrue(exam.answer(deck[0], True))
        now[0] = 99999.0  # clock runs on after the exam ended
        report = exam.report()
        self.assertFalse(report["expired"])
        self.assertEqual(report["elapsed_seconds"], 95.0)

    def test_settle_counts_tap_before_limit_only(self):
        deck = cards()
        now = [0.0]
        exam = f.ExamSession(deck, minutes=1,
                             clock=lambda: now[0])
        now[0] = 61.0
        # A fresh answer after the limit is still rejected;
        # settling the pre-limit tap (feedback pause crossed
        # the limit) counts, like the phone.
        self.assertFalse(exam.answer(deck[0], True))
        self.assertTrue(exam.answer(deck[0], True,
                                    settle=True))
        self.assertFalse(exam.answer(deck[0], True,
                                     settle=True))  # no double
        self.assertFalse(exam.answer(f.Card("qx", "ax"), True,
                                     settle=True))  # foreign
        report = exam.finish()
        self.assertEqual(report["correct"], 1)
        self.assertFalse(exam.answer(deck[1], True,
                                     settle=True))  # finished

    def test_desktop_commit_settles_and_tap_checks(self):
        app = read("flashdrill_app.py")
        self.assertIn("self.exam.answer(card, correct, "
                      "settle=True)", app)
        # The tap itself is expiry-checked before the pause.
        start = app.index("def _answer_mc")
        block = app[start:app.index("def _flush_mc_pending",
                                    start)]
        self.assertIn("self.exam.expired", block)
        self.assertLess(block.index("self.exam.expired"),
                        block.index("_mc_pending ="))

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const over = m.examReport(4, {a: true}, 3600, 600);"
            "const under = m.examReport(4, {a: true}, 59.6, 600);"
            "console.log(JSON.stringify(["
            "  over.elapsedSeconds, over.expired,"
            "  under.elapsedSeconds, under.expired,"
            "  m.examTimeUp({startedAt: 0, limitSeconds: 60},"
            "               59999),"
            "  m.examTimeUp({startedAt: 0, limitSeconds: 60},"
            "               60000),"
            "  m.examTimeUp(null, 999999)]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout),
                         [600, True, 59, False,
                          False, True, False])
        js = read("mobile", "app.js")
        start = js.index("function answerMc(i)")
        block = js[start:js.index("function snapshotMastered",
                                  start)]
        self.assertIn("examTimeUp(exam, Date.now())", block)
        self.assertIn("finishExam(true); return;", block)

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
