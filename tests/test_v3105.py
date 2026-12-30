"""v3.10.5 regression: sheet closing intercept + workflow health.

The closing sheet layer was pointer-events:none, so taps
during the 220ms exit fell through to reveal/grade behind
it (elementFromPoint hit-test).  Closing now intercepts;
opening another sheet finishes closing ones instantly so a
higher tier never blocks the sheet beneath.  Drag opacity
is single-fade, backup merge toasts skipped decks, photo
decode validates natural size, Animator honours short
durations, and workflows fail loudly without signing /
append release notes instead of overwriting.
"""
import math
import pathlib
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ClosingIntercept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = read("mobile", "style.css")
        cls.js = read("mobile", "app.js")

    def test_closing_intercepts_taps(self):
        block = self.css.split(".closing{", 1)[1].split("}", 1)[0]
        self.assertIn("pointer-events:auto", block)
        self.assertNotIn("pointer-events:none", block)

    def test_closing_card_single_fade(self):
        self.assertIn(".closing .sheet-card", self.css)
        # dragging keeps inherit (follows entrance fade, F);
        # closing card opacity:1 (higher specificity) stops
        # the container x card double fade on exit.
        drag = self.css.rsplit(
            ".sheet-dragging .sheet-card,.sheet-settling "
            ".sheet-card{", 1)[1].split("}", 1)[0]
        self.assertIn("opacity:inherit", drag)
        closing = self.css.split(
            ".closing .sheet-card,#sheet.closing .sheet-card{",
            1)[1].split("}", 1)[0]
        self.assertIn("opacity:1", closing)

    def test_show_sheet_finishes_closing_cross_tier(self):
        show = self.js.split("function showSheet(", 1)[1]
        show = show.split("function hideSheet(", 1)[0]
        self.assertIn('querySelectorAll(".closing")', show)
        self.assertIn("el.hidden = true", show)

    def test_card_inert_container_live_kept(self):
        hide = self.js.split("function hideSheet(", 1)[1]
        hide = hide.split("function openModeSheet(", 1)[0]
        self.assertIn("sheet.inert = false", hide)
        self.assertIn("card.inert = true", hide)


class SkippedToastAndPhoto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")

    def test_skipped_toast_bilingual_and_used(self):
        self.assertIn('backupSkipped: "完全相同的牌組已跳過',
                      self.js)
        self.assertIn('backupSkipped: "Identical decks skipped',
                      self.js)
        self.assertIn("plan.skipped.length", self.js)

    def test_photo_natural_size_validated(self):
        self.assertIn("function photoDecodePlan(", self.js)
        self.assertIn("img.naturalWidth", self.js)
        self.assertIn("PHOTO_MAX_PIXELS", self.js)


class AnimatorShortDuration(unittest.TestCase):
    def test_short_duration_honoured_and_capped(self):
        self.assertAlmostEqual(app.animator_omega(80), 11.0 / 0.08)
        self.assertEqual(app.animator_omega(16), 180.0)
        for junk in (0, -5, float("nan"), float("inf"), None):
            value = app.animator_omega(junk)
            self.assertTrue(math.isfinite(value))
            self.assertLessEqual(value, 180.0)

    def test_short_spring_settles_near_duration(self):
        omega = app.animator_omega(80)
        spring = app.Spring(0.0, 1.0, stiffness=omega * omega,
                            damping=2.0 * omega)
        elapsed = 0.0
        while elapsed < 5 and not spring.settled(0.001, 0.02):
            spring.step(0.001)
            elapsed += 0.001
        # measured 1.33x (old cap 60 gave ~1.93x)
        self.assertLessEqual(elapsed * 1000 / 80, 1.4)


class WorkflowHealth(unittest.TestCase):
    def test_apk_fails_without_signing_no_debug_fallback(self):
        apk = read(".github", "workflows", "build-apk.yml")
        self.assertNotIn("assembleDebug", apk)
        self.assertIn("refusing to publish an unsigned/debug",
                      apk)
        self.assertIn("exit 1", apk)

    def test_both_workflows_append_notes(self):
        for name in ("build-apk.yml", "build-exe.yml"):
            wf = read(".github", "workflows", name)
            self.assertIn("append_body: true", wf, name)
            self.assertIn("body_path: release-notes.md", wf, name)
            # newest notes entry tracks the app version
            first = wf.split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), name)
            self.assertIn("牌組封面＋今日推薦", wf, name)

    def test_aab_manual_dispatch_only(self):
        aab = read(".github", "workflows", "build-aab.yml")
        self.assertIn("workflow_dispatch:", aab)
        self.assertNotIn("push:", aab.split("jobs:")[0])

    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}",
                      read("mobile", "sw.js"))
        self.assertIn("## [3.10.5]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
