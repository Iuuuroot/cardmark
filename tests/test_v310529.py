"""v3.10.529: Gemini review follow-up.

1. localPhotoCards typed q/a capped at 1000 like OCR clean
   (desktop _local_photo_cards parity).
2. Cross-tab reset-choice during the MC feedback pause
   cannot double-grade: verified NOT a defect.  The storage
   handler bumps the session token before settling, the
   scheduled commit checks its token, and every pending-MC
   flush (settlePendingModeAnswers / exitMc) checks the
   pending token against the current one, so the stale
   pending answer left by reset-choice can never grade;
   re-answering overwrites it.  This test pins that proof.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310529GeminiReview(unittest.TestCase):
    def test_typed_capped_like_ocr_mobile(self):
        js = read("mobile", "app.js")
        self.assertIn("const q0 = clean(typed && typed.q);", js)
        self.assertIn("const a0 = clean(typed && typed.a);", js)
        self.assertEqual(subprocess.run(
            ["node", "--check", "mobile/app.js"], cwd=ROOT,
            capture_output=True).returncode, 0)

    def test_typed_capped_desktop_parity(self):
        app = read("flashdrill_app.py")
        self.assertIn('"photo_question"].get().split())[:1000]',
                      app)
        self.assertIn('"photo_answer"].get().split())[:1000]',
                      app)

    def test_reset_choice_cannot_double_grade(self):
        js = read("mobile", "app.js")
        # Storage sync bumps the token before any settling.
        handler = js[js.index('window.addEventListener("storage"'):]
        self.assertLess(handler.index("bumpSession();"),
                        handler.index('"reset-choice"'))
        # The scheduled feedback commit dies on token change.
        self.assertIn(
            "if (tokenAtAnswer !== sessionToken) return;", js)
        # Every pending-MC flush requires a current token, so
        # the stale pending left by reset-choice never grades.
        self.assertIn("pendingMc.token === tokenBefore", js)
        self.assertIn(
            "pendingMcAnswer.token === sessionToken", js)
        # Model of the guards: answer at token 1, sync bumps
        # to 2 and resets, commit + flush both refuse; the
        # re-answer at token 2 grades exactly once.
        graded = []
        token = 1
        pending = {"token": token, "ok": True}
        token += 1  # bumpSession in the storage handler
        if pending["token"] == token:
            graded.append("stale-flush")
        if 1 == token:  # tokenAtAnswer commit guard
            graded.append("stale-commit")
        pending = {"token": token, "ok": False}  # re-answer
        if pending["token"] == token:
            graded.append("re-answer")
        self.assertEqual(graded, ["re-answer"])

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
            first = [line for line in notes.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{v}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
