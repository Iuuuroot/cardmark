"""v3.4.3: only the Show-answer button reveals the answer.

The user clarified v3.4.2 tap-to-flip was the opposite of what
they wanted, and tapping made the card wobble. Contract, same on
desktop and mobile:
- Tapping/clicking the card body (photo included) does nothing:
  no reveal, no hide, no press-scale/flip/rotateX animation.
- Only the Show-answer button reveals (desktop Space is its
  keyboard equivalent, reveal-only); MC/exam options still block
  it so an answer can never leak or be bypassed.
- Mobile swipe-to-grade is kept, but only grades after the
  answer is showing; swiping before revealing reveals nothing.
  Taps, scrolls, drags and long presses are inert.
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


class RevealOnlyTests(unittest.TestCase):
    def test_no_toggle_reveal_api(self):
        self.assertFalse(hasattr(SessionController, "toggle_reveal"))

    def test_reveal_is_one_way(self):
        session = make_session()
        self.assertFalse(session.revealed)
        self.assertTrue(session.reveal())
        self.assertTrue(session.revealed)
        self.assertTrue(session.reveal())  # never hides again
        self.assertTrue(session.revealed)
        self.assertIsNotNone(session.grade(3))

    def test_grade_requires_button_reveal(self):
        session = make_session()
        self.assertIsNone(session.grade(3))
        session.reveal()
        self.assertIsNotNone(session.grade(3))


class DesktopWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")

    def test_card_body_click_is_inert(self):
        for gone in ("_bind_card_flip", "_on_card_press",
                     "_on_card_release", "_flip_card", "_flip_allowed",
                     "toggle_reveal", "_card_press", "0.985"):
            self.assertNotIn(gone, self.app)

    def test_reveal_button_and_space_reveal_only(self):
        self.assertIn("command=self._reveal", self.app)
        space = self.app.split("def _on_space")[1].split("def ")[0]
        self.assertIn("self._reveal()", space)
        self.assertIn('self.practice_kind in ("mc", "exam", "learn")', space)
        self.assertIn("self._mc_current is not None", space)

    def test_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")


class MobileWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")
        cls.html = (ROOT / "mobile" / "index.html").read_text(
            encoding="utf-8")

    def test_tap_does_not_reveal_or_hide(self):
        for gone in ("tapFlipAction", "flipCard", "flip-in"):
            self.assertNotIn(gone, self.js)
        # aria-pressed now legitimately marks toggle buttons
        # (mode tiles, stars, chips) — but never the card itself:
        # the card is not a toggle and tapping it does nothing.
        card_tag = self.html.split('<article id="card"')[1] \
            .split(">")[0]
        self.assertNotIn("aria-pressed", card_tag)
        self.assertNotIn('role="button"', card_tag)
        # tabindex="-1" (v3.8.4) is programmatic focus only --
        # never a Tab stop, never a button; tapping stays inert.
        self.assertNotIn('tabindex="0"', card_tag)
        if "tabindex" in card_tag:
            self.assertIn('tabindex="-1"', card_tag)
        gesture = self.js.split('cardEl.addEventListener('
                                '"pointerdown"')[1] \
            .split('cardEl.addEventListener("pointercancel"')[0]
        self.assertNotIn("aria-pressed", gesture)
        self.assertNotIn('"pressed"', gesture)
        self.assertNotIn("revealAnswer", gesture)
        self.assertNotIn("revealed = true", gesture)
        self.assertIn('$("reveal").addEventListener("click", '
                      "revealAnswer)", self.js)

    def test_no_wobble_animation(self):
        for gone in ("#card.pressed", ".flip-in", "card-flip",
                     "rotateX", "scale(.985)"):
            self.assertNotIn(gone, self.css)
        card_rule = self.css.split("#card{")[1].split("}")[0]
        self.assertNotIn("transform", card_rule)
        self.assertNotIn("transition", card_rule)
        self.assertNotIn("cursor:pointer", card_rule)
        self.assertIn("touch-action:pan-y", card_rule)

    def test_swipe_grades_only_after_reveal(self):
        for event in ("pointerdown", "pointerup", "pointercancel"):
            self.assertIn(f'"{event}"', self.js)
        self.assertIn("classifyCardGesture", self.js)
        swipe = self.js.split("const endPress")[1].split("};")[0]
        # v3.10.551: endPress re-checks swipeGradeable
        # (revealed, mode, sheet/page, assessment lock).
        self.assertIn("if (!swipeGradeable()) return;", swipe)
        self.assertIn("grade(gesture ===", swipe)
        self.assertNotIn('cardEl.addEventListener("click"', self.js)
        # role="button" belongs to the file-picker labels, never
        # to the card (it must not read as tappable).
        card_tag = self.html.split('<article id="card"')[1] \
            .split(">")[0]
        self.assertNotIn('role="button"', card_tag)

    def test_footer_hint_correct(self):
        # v3.7.4 minimal: the reveal hint line left the main
        # screen; only the Show-answer button reveals.
        self.assertNotIn('data-i18n="revealHint"', self.html)
        self.assertNotIn("點卡片翻面", self.js)
        self.assertNotIn("點卡片翻面", self.html)


if __name__ == "__main__":
    unittest.main()
