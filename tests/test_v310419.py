"""v3.10.419: motion rhythm / reduced motion parity."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()


class MotionRhythm(unittest.TestCase):
    def test_mc_dwell_parity(self):
        # Desktop truth: 900/1200 normal, 250 reduced.
        self.assertEqual(flashdrill.mc_feedback_delay_ms(True), 900)
        self.assertEqual(flashdrill.mc_feedback_delay_ms(False), 1200)
        self.assertEqual(
            flashdrill.mc_feedback_delay_ms(True, True), 250)
        self.assertEqual(
            flashdrill.mc_feedback_delay_ms(False, True), 250)
        # Mobile mirrors it, reduced included.
        self.assertIn(
            "function mcFeedbackPauseMs(ok, reducedMotion)", JS)
        self.assertIn("if (reducedMotion) return 250;", JS)
        self.assertIn("const MC_FEEDBACK_OK_MS = 900;", JS)
        self.assertIn("const MC_FEEDBACK_WRONG_MS = 1200;", JS)

    def test_wait_subtracts_only_playing_exit(self):
        # Reduced: exitMs 0, so the 250ms dwell is not cut
        # by a 200ms exit that never plays.
        self.assertIn(
            "cardAdvancePlan(prefersReducedMotion()).exitMs", JS)
        self.assertNotIn(
            "mcFeedbackPauseMs(ok) -\n        CARD_ADVANCE_EXIT_MS",
            JS)

    def test_reduced_motion_css_guards(self):
        # Looping shimmer cannot flash at .01ms, and the
        # deck sheet slide is named like every other sheet.
        self.assertIn("animation-iteration-count:1!important", CSS)
        self.assertIn("#deck-sheet,#deck-sheet .deck-card{", CSS)
        self.assertIn("animation-delay:0ms !important", CSS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
