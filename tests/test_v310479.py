"""v3.10.479: gestures re-checked, the stamp keeps its promise.

A diagonal swipe (80px across, 60px down on a 360px card)
armed the Good/Again stamp in the drag-follow (1.2
dominance) yet classified as nothing on release (1.5), so
the badge promised a grade the release refused.  A flick
that paused before release also graded: gestureVelocity
honestly reported 0 for the still finger, classify read
0 as "unmeasured" and fell back to the whole-press
average, so flick-pause-release inside 350ms counted as
a flick.  And a swipe whose card changed under the finger
(keyboard/other-hand grade + reveal mid-swipe) could grade
the next card; the press now carries its card identity.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310479Gestures(unittest.TestCase):
    def test_mobile_gesture_decisions(self):
        code = (
            "const m = require(%s);"
            "const v = m.gestureVelocity("
            "  [{pos:0,at:0},{pos:40,at:20}], 80, 40);"
            "console.log(JSON.stringify([v,"
            "  m.classifyCardGesture(40,2,80,"
            "    {width:360, velocityX:v}),"
            "  m.classifyCardGesture(40,2,80,{width:360}),"
            "  m.classifyCardGesture(40,2,80,"
            "    {width:360, velocityX:null}),"
            "  m.swipeDragOffset(80,60,360).armed,"
            "  m.classifyCardGesture(80,60,2000,{width:360}),"
            "  m.classifyCardGesture(-80,60,2000,{width:360}),"
            "  m.swipeDragOffset(80,80,360),"
            "  m.classifyCardGesture(80,80,2000,{width:360}),"
            "  m.classifyCardGesture(90,80,200,{width:360})]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [
            0, None, "swipe-right", "swipe-right", True,
            "swipe-right", "swipe-left", None, None, None])

    def test_press_carries_card_identity(self):
        js = read("mobile", "app.js")
        self.assertIn("press = { id: e.pointerId, card: current(),",
                      js)
        self.assertIn("if (current() !== press.card) {", js)
        self.assertIn(
            "const gesture = cancelled || current() !== done.card",
            js)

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
