"""v3.4.2: tap/click the card itself to flip (desktop + mobile).

Behaviour contract, identical on both platforms:
- tap reveals, tap again hides; the Show-answer button stays.
- While multiple-choice options are showing (MC mode, or an exam
  question with options) a tap must never reveal the answer.
- An exam question with no buildable options keeps the normal
  reveal flow, so flipping is allowed there.
- Mobile swipes grade only after revealing; scrolls, drags and
  long presses are inert (classifyCardGesture, Node-tested).
"""
import unittest
from pathlib import Path

import flashdrill
from flashdrill import Card
from flashdrill_app import SessionController

ROOT = Path(__file__).resolve().parent.parent


def make_session(n=3):
    cards = [Card(question=f"Q{i}", answer=f"A{i}", source="t.md")
             for i in range(n)]
    return SessionController(cards, {})


class ToggleRevealTests(unittest.TestCase):
    def test_tap_reveals_then_hides(self):
        session = make_session()
        self.assertFalse(session.revealed)
        self.assertIs(session.toggle_reveal(), True)
        self.assertTrue(session.revealed)
        self.assertIs(session.toggle_reveal(), False)
        self.assertFalse(session.revealed)

    def test_hiding_records_nothing(self):
        session = make_session()
        session.toggle_reveal()
        session.toggle_reveal()
        self.assertEqual(session.reviewed, 0)
        self.assertEqual(session.index, 0)
        self.assertEqual(session.stats, {})
        # Grading still requires a fresh reveal after hiding.
        self.assertIsNone(session.grade(3))
        session.toggle_reveal()
        self.assertIsNotNone(session.grade(3))

    def test_no_card_no_flip(self):
        self.assertIsNone(make_session(0).toggle_reveal())
        session = make_session(1)
        session.skip()
        self.assertIsNone(session.toggle_reveal())


class DesktopWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")

    def test_card_body_and_photo_are_bound(self):
        self.assertIn("for widget in (self.card_outer, self.card_bg, "
                      "self.txt_card):", self.app)
        self.assertIn("self._bind_card_flip(label)", self.app)
        self.assertIn('"<ButtonPress-1>"', self.app)
        self.assertIn('"<ButtonRelease-1>"', self.app)

    def test_mc_and_exam_options_block_flip(self):
        self.assertIn('self.practice_kind in ("mc", "exam")', self.app)
        self.assertIn("and self._mc_current is not None", self.app)

    def test_drag_and_long_press_do_not_flip(self):
        self.assertIn("moved > 6", self.app)
        self.assertIn("> 0.6", self.app)

    def test_reveal_button_and_space_still_work(self):
        self.assertIn("command=self._reveal", self.app)
        self.assertIn("def _on_space", self.app)

    def test_version(self):
        self.assertEqual(flashdrill.__version__, "3.4.2")


class MobileWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")
        cls.html = (ROOT / "mobile" / "index.html").read_text(
            encoding="utf-8")

    def test_pointer_gestures_drive_flip_and_swipe(self):
        for event in ("pointerdown", "pointerup", "pointercancel"):
            self.assertIn(f'"{event}"', self.js)
        self.assertIn("classifyCardGesture", self.js)
        self.assertIn("tapFlipAction", self.js)
        self.assertIn('gesture === "tap"', self.js)

    def test_swipe_cannot_bypass_mc_options(self):
        self.assertIn('if (mcCurrent && practiceKind !== "normal") return;',
                      self.js)

    def test_photo_tap_flips_and_motion_is_respectful(self):
        self.assertIn("pointer-events:none", self.css)
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn(".flip-in", self.css)
        self.assertIn('role="button"', self.html)

    def test_tap_hint_string_not_shadowed(self):
        # The footer hint used to share the "hint" key with the hint
        # button, so it rendered as the button label instead.
        self.assertIn("tapHint:", self.js)
        self.assertIn('data-i18n="tapHint"', self.html)


if __name__ == "__main__":
    unittest.main()
