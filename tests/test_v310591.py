"""v3.10.591: accessibility re-checked, a finished game
hands focus to Restart and the warning banner waits.

Finishing the typing sprint or the blocks game disabled
the input keyboard focus was in, so focus fell to <body>.
The runtime recovery banner auto-dismissed on its timer
even while focus/pointer was inside it (the toast learned
to pause in v576; the banner had not).  Quick search said
collapsed over a visible list, put a plain paragraph
inside its listbox, and left an empty activedescendant.
The sprint clock (aria-live="off") never announced its
last 10 seconds the way the exam does.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310591Accessibility(unittest.TestCase):
    def test_finished_game_focuses_restart(self):
        js = read("mobile", "app.js")
        self.assertIn("const sprintHadFocus =", js)
        self.assertIn(
            '$("sprint-restart").focus({ preventScroll: true })',
            js)
        self.assertIn("const blocksHadFocus =", js)
        self.assertIn(
            '$("blocks-restart").focus({ preventScroll: true })',
            js)
        # Focus is captured before the controls disable.
        self.assertLess(js.index("const sprintHadFocus ="),
                        js.index(
                            'setDisabled($("sprint-input"), true)'))
        self.assertLess(js.index("const blocksHadFocus ="),
                        js.index(
                            'setDisabled($("blocks-input"), true)'))

    def test_recovery_banner_pauses_while_used(self):
        js = read("mobile", "app.js")
        for needle in ("function armRecoveryTimer(ms)",
                       "function pauseRecoveryTimer()",
                       "function resumeRecoveryTimer()",
                       "recoveryFocusWithin = true; "
                       "pauseRecoveryTimer();",
                       "recoveryHovering = true; "
                       "pauseRecoveryTimer();",
                       "armRecoveryTimer(autoMs);",
                       "Math.max(recoveryHoldRemaining, 1200)"):
            self.assertIn(needle, js)
        # The old unconditional auto-dismiss is gone.
        self.assertNotIn(
            "recoveryAutoTimer = setTimeout(() => {", js)

    def test_palette_combobox_tells_the_truth(self):
        html = read("mobile", "index.html")
        self.assertIn('aria-autocomplete="list"', html)
        self.assertNotIn('aria-activedescendant=""', html)
        js = read("mobile", "app.js")
        self.assertIn(
            'input.setAttribute("aria-expanded", "true");', js)
        self.assertIn(
            '$("palette-input").setAttribute('
            '"aria-expanded", "false");', js)
        self.assertIn('row.setAttribute("role", "option");', js)
        self.assertIn(
            'row.setAttribute("aria-disabled", "true");', js)
        self.assertIn(
            'input.removeAttribute("aria-activedescendant");',
            js)
        self.assertNotIn(
            'paletteAt >= 0 ? "palette-opt-" + paletteAt : ""',
            js)

    def test_sprint_announces_last_ten_seconds(self):
        js = read("mobile", "app.js")
        self.assertIn(
            'sprintAnnounceCritical: "打字競速最後 10 秒"', js)
        self.assertIn(
            'sprintAnnounceCritical: '
            '"Typing sprint: last 10 seconds"', js)
        self.assertIn('announce(t("sprintAnnounceCritical"));',
                      js)
        self.assertIn("lastSprintUrgency = null;", js)
        self.assertIn("sprint.remaining <= 10", js)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            top = [line for line in notes.splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{f.__version__} —", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)
            self.assertNotIn("v3.10.586 —", notes)


if __name__ == "__main__":
    unittest.main()
