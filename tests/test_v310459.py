"""v3.10.459: four modes re-checked — switching settles.

The exit buttons settled a just-answered card inside the
feedback pause (Learn v3.10.427, MC v3.10.393, exam
v3.10.424), but switching scope/mode/deck in that same
window dropped it ungraded: start() cleared every pending
answer, and entering Learn/exam/MC cleared learn/exam
before start() could see them.  Leaving a Learn round by
switching also skipped the mistake-book collection the
exit button does (v3.10.392).  Desktop already flushes
pending MC on every session-ending entry; the phone now
matches for Learn/MC/exam.  Match has no pending answer.
"""
import json
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


def block(start, end):
    body = JS[JS.index(start):]
    return body[:body.index(end)]


class FourModesSettleOnSwitch(unittest.TestCase):
    def test_settle_helper_covers_three_modes(self):
        body = block("function settlePendingModeAnswers()",
                     "function exitExam()")
        # Remote lock still cancels scoring, callback stays
        # live to reset flags (no bump on that path).
        self.assertIn("remoteAssessmentBlocked()", body)
        self.assertLess(body.index("remoteAssessmentBlocked()"),
                        body.index("bumpSession()"))
        # Callback invalidated before settling: no double grade.
        self.assertLess(body.index("bumpSession()"),
                        body.index("commitLearn(pendingLearn.ok)"))
        self.assertIn("pendingLearn.token === tokenBefore", body)
        self.assertIn("pendingMc.token === tokenBefore", body)
        self.assertIn("pendingExam.exam === exam", body)
        self.assertIn("recordMastered(pendingExam.card", body)
        self.assertIn("grade(pendingMc.ok ? 3 : 1", body)
        # Desktop reference: flush on session-ending entries.
        self.assertIn("def _flush_mc_pending", APP)

    def test_start_settles_instead_of_dropping(self):
        body = block("function start(jumpTo, keepKind, cardsOverride)",
                     "function current()")
        self.assertIn("settlePendingModeAnswers();", body)
        self.assertIn("collectLearnMissed();", body)
        self.assertNotIn("pendingExamAnswer = null;", body)
        self.assertNotIn("pendingMcAnswer = null;", body)
        self.assertNotIn("pendingLearnAnswer = null;", body)
        self.assertLess(body.index("settlePendingModeAnswers();"),
                        body.index("bumpSession();"))

    def test_mode_entries_settle_after_eligibility(self):
        learn = block("function startLearn()", "function commitLearn")
        self.assertLess(learn.index('toast(t("learnNo"))'),
                        learn.index("settlePendingModeAnswers();"))
        self.assertIn("collectLearnMissed();", learn)
        exam = block("function startExam(count, minutes, scope, kind)",
                     "let lastExamBarKey")
        self.assertLess(exam.index('toast(t("mcNo"))'),
                        exam.index("settlePendingModeAnswers();"))
        self.assertIn("collectLearnMissed();", exam)
        self.assertNotIn("pendingExamAnswer = null;", exam)
        mc = block('$("mc-mode").addEventListener',
                   "let examAvailable")
        # Settle before learn/exam are cleared, or start()
        # would find nothing left to settle.
        self.assertLess(mc.index("settlePendingModeAnswers();"),
                        mc.index("learn = null;"))
        self.assertIn("collectLearnMissed();", mc)

    def test_learn_missed_collected_once_on_switch(self):
        body = block("function collectLearnMissed()",
                     "function exitExam()")
        self.assertIn('practiceKind !== "learn"', body)
        self.assertIn("learn.done", body)
        self.assertIn("recordMastered(card, 1)", body)
        # Exit button keeps its own toast-counted collection.
        exit_body = block("function exitLearn()", "function exitMc()")
        self.assertIn("learnExitedMissed", exit_body)

    def test_version_consistent(self):
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = (ROOT / ".github/workflows" / wf).read_text()
            # v3.10.460: top note moves on each version;
            # this guard only keeps the shared markers.
            self.assertIn(f"v{version} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
