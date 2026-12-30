"""v3.10.454: gestures re-checked — no misfire.

Only the primary contact (touch / pen tip / left mouse)
starts a gesture, on every surface.  Before, the card only
excluded right/middle mouse (a pen barrel/eraser swipe
could grade), the sheet never checked isPrimary (a second
finger alone could drag it), and the photo canvas checked
nothing (right-click drew).  Chorded buttons and a move
that no longer reports the primary button held cancel
instead of grading/closing/drawing, and lost pointer
capture / window blur no longer strand a sheet, page or
half-drawn mark mid-travel.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class GestureRecheck(unittest.TestCase):
    def test_primary_pointer_guard_exported(self):
        self.assertIn("function primaryGesturePointer(e) {", JS)
        self.assertIn("function gesturePointerHeld(e) {", JS)
        self.assertIn("primaryGesturePointer, gesturePointerHeld,", JS)
        # The old per-surface disagreements are gone.
        self.assertNotIn(
            'e.pointerType === "mouse" && e.button !== 0', JS)
        self.assertNotIn("e.button > 0 || sheet.hidden", JS)
        self.assertNotIn("!e.isPrimary ||", JS)

    def test_every_surface_uses_the_guard(self):
        # Card, photo, sheet (start + re-grab) and edge-back
        # all gate pointerdown on the same guard.
        self.assertGreaterEqual(
            JS.count("primaryGesturePointer(e)"), 6)
        photo = JS[JS.index('canvas.addEventListener("pointerdown"'):]
        photo = photo[:photo.index('canvas.addEventListener("pointermove"')]
        self.assertIn("if (!primaryGesturePointer(e)) return;", photo)
        # Capture failure must not strand the active pointer.
        self.assertIn(
            "try { canvas.setPointerCapture(e.pointerId); }", photo)

    def test_chord_or_missed_release_cancels(self):
        self.assertGreaterEqual(JS.count("gesturePointerHeld(e)"), 4)
        self.assertIn("chord / missed release: never grade", JS)
        self.assertIn(
            "Chord / missed release: spring home, never close", JS)
        self.assertIn(
            "Chord / missed release: spring home, never pop", JS)

    def test_lost_capture_and_blur_cancel(self):
        # Card already had both; photo/sheet/edge now match.
        self.assertGreaterEqual(JS.count('"lostpointercapture"'), 4)
        self.assertGreaterEqual(
            JS.count('window.addEventListener("blur"'), 4)
        self.assertIn(
            'sheet.addEventListener("lostpointercapture"', JS)
        self.assertIn(
            'page.addEventListener("lostpointercapture"', JS)
        self.assertIn(
            'canvas.addEventListener("lostpointercapture"', JS)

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
