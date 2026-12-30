"""v3.10.453: animation re-checked — iOS-smooth.

Every CSS keyframe moves transform/opacity only (the
masthead title animated letter-spacing, laying out every
frame, and a dead background-position skeleton sweep sat
in the sheet).  The reveal / MC-feedback height morphs
had no cap, so a photo or long answer laid out the whole
column every frame; past 180px they snap like the sheet
morph.  Main had two WAAPI owners (mode slide vs card
advance) stacking on the same transform/opacity.  Match
tiles cascaded uncapped, invisible yet tappable.  Desktop
stats slide re-packed on every tick.
"""
import pathlib
import re
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class AnimationRecheck(unittest.TestCase):
    def test_keyframes_transform_opacity_only(self):
        blocks = re.findall(
            r"@keyframes\s+([\w-]+)\{((?:[^{}]|\{[^{}]*\})*)\}",
            CSS)
        self.assertGreater(len(blocks), 10)
        for name, body in blocks:
            props = set(re.findall(r"([a-z-]+)\s*:", body))
            self.assertLessEqual(
                props, {"transform", "opacity"},
                f"{name} animates {props}")
        self.assertNotIn("background-position:180%", CSS)

    def test_height_morph_budget_wired(self):
        self.assertIn("function heightMorphPlan(", JS)
        self.assertIn("heightMorphPlan,\n", JS)  # exported
        self.assertIn("heightMorphPlan(\n        fromH,", JS)
        self.assertIn("heightMorphPlan(\n        0, fb.offsetHeight", JS)
        # The old uncapped reveal condition is gone (the
        # toast pill morph keeps its own small-pill check).
        reveal = JS[JS.index("function revealAnswer()"):]
        reveal = reveal[:reveal.index("function", 10)]
        self.assertNotIn("Math.abs(toH - fromH) > 2", reveal)

    def test_main_single_animation_owner(self):
        slide = JS[JS.index("function slideForModeChange()"):]
        slide = slide[:slide.index("function animateNextCardIn")]
        self.assertIn("while (cardAdvanceAnim)", slide)
        advance = JS[JS.index("function animateNextCardIn"):]
        advance = advance[:advance.index("function transitionAdvance")]
        self.assertIn("modeSlideAnim.cancel()", advance)
        exit_ = JS[JS.index("function transitionAdvance"):]
        exit_ = exit_[:exit_.index("let segNavs")]
        self.assertIn("modeSlideAnim.cancel()", exit_)

    def test_match_stagger_capped_and_desktop_slide(self):
        self.assertIn("Math.min(i * 35, 140)", JS)
        self.assertNotIn('(i * 35) + "ms"', JS)
        self.assertIn("def _slide_stats_label(", APP)
        self.assertIn("_stats_slide_pad", APP)
        self.assertNotIn(
            "lambda v: self.lbl_stats.pack_configure", APP)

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
