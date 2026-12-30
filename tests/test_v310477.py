"""v3.10.477: flip animation re-checked, no grading unseen.

Desktop _show_current refreshed the chrome (grade row, MC
options, speak/favorite/undo) for the new card state at
once, but the card text only swapped at the flip midpoint
(190ms) / slide swap (120ms).  Space then 3 inside the
flip-out graded a card whose answer had never rendered;
grade then Space inside the slide-out revealed the next
card before its question appeared; star/edit/delete hit
the next card while the old one was still visible.  Study
input now locks until the swap lands (the phone already
slot-locked reveal/grade for 200ms), and unlocks at the
midpoint/swap even if the render raises.

On the phone the reveal height morph animates the
persistent #card node, so switching mode/scope/deck (or
rotating) inside its 340ms forced the old card's height
onto the new card and clipped it; those paths cancel the
reveal animations now, and the hint/MC-feedback rises are
tracked with them instead of stacking untracked.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")
MOBILE = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class _FakeAnimator:
    def __init__(self):
        self.calls = []  # (key, target, on_done)

    def animate(self, key, start, target, duration_ms,
                easing, on_update, on_done=None):
        self.calls.append((key, target, on_done))

    def cancel(self, key):
        pass

    def done_for(self, key, target=None):
        for k, t, cb in reversed(self.calls):
            if k == key and cb is not None and (
                    target is None or t == target):
                return cb
        raise AssertionError(f"no on_done for {key} {target}")


def _fake_app():
    obj = app.FlashdrillApp.__new__(app.FlashdrillApp)
    obj._card_token = 0
    obj._card_phase = None
    obj._card_pending_render = None
    obj._card_dx = obj._card_dy = 0.0
    obj._card_fade = 1.0
    obj._card_scale = 1.0
    obj._reduce_motion = False
    obj.animator = _FakeAnimator()
    obj.btn_reveal = object()
    obj.mc_buttons = []
    obj._mc_current = None
    obj._mc_answered = False
    obj.lock_history = []
    obj._update_buttons = lambda: obj.lock_history.append(
        obj._card_input_locked())
    obj._set_card_dx = lambda v: setattr(obj, "_card_dx", v)
    obj._set_card_dy = lambda v: setattr(obj, "_card_dy", v)
    obj._set_card_fade = lambda v: setattr(obj, "_card_fade", v)
    obj._set_card_scale = lambda v: setattr(obj, "_card_scale", v)
    obj._layout_card = lambda: None
    return obj


class LockPhases(unittest.TestCase):
    def test_only_pre_swap_phases_lock(self):
        self.assertTrue(app.card_transition_input_locked("flip-out"))
        self.assertTrue(app.card_transition_input_locked("out"))
        for phase in ("flip-in", "in", None, "", "bogus"):
            self.assertFalse(
                app.card_transition_input_locked(phase), phase)


class FlipLock(unittest.TestCase):
    def test_grade_locked_until_midpoint_renders(self):
        obj = _fake_app()
        rendered = []
        obj._transition_card("flip", lambda: rendered.append(1))
        # Answer not on screen yet: locked, not rendered,
        # chrome told to disable.
        self.assertEqual(obj._card_phase, "flip-out")
        self.assertTrue(obj._card_input_locked())
        self.assertEqual(rendered, [])
        self.assertEqual(obj.lock_history, [True])
        # Midpoint swaps content and unlocks while the card
        # is still expanding.
        obj.animator.done_for("card-scale", 0.04)()
        self.assertEqual(rendered, [1])
        self.assertEqual(obj._card_phase, "flip-in")
        self.assertFalse(obj._card_input_locked())
        self.assertEqual(obj.lock_history, [True, False])
        obj.animator.done_for("card-scale", 1.0)()
        self.assertIsNone(obj._card_phase)

    def test_slide_locked_until_swap_renders(self):
        obj = _fake_app()
        rendered = []
        obj._transition_card("slide", lambda: rendered.append(1), 1)
        self.assertEqual(obj._card_phase, "out")
        self.assertTrue(obj._card_input_locked())
        self.assertEqual(rendered, [])
        obj.animator.done_for("card-fade", 0.0)()
        self.assertEqual(rendered, [1])
        self.assertEqual(obj._card_phase, "in")
        self.assertFalse(obj._card_input_locked())
        self.assertEqual(obj.lock_history, [True, False])

    def test_interrupted_flip_midpoint_never_renders_stale(self):
        obj = _fake_app()
        rendered = []
        obj._transition_card("flip", lambda: rendered.append("old"))
        midpoint = obj.animator.done_for("card-scale", 0.04)
        # A slide interrupts the flip-out: latest render wins,
        # the chained midpoint must not render the stale one
        # or unlock early.
        obj._transition_card("slide", lambda: rendered.append("new"), 1)
        self.assertEqual(obj._card_phase, "out")
        midpoint()
        self.assertEqual(rendered, [])
        self.assertTrue(obj._card_input_locked())
        obj.animator.done_for("card-fade", 0.0)()
        self.assertEqual(rendered, ["new"])
        self.assertFalse(obj._card_input_locked())

    def test_render_failure_still_unlocks(self):
        obj = _fake_app()

        def boom():
            raise RuntimeError("render died")

        obj._transition_card("flip", boom)
        with self.assertRaises(RuntimeError):
            obj.animator.done_for("card-scale", 0.04)()
        self.assertEqual(obj._card_phase, "flip-in")
        self.assertFalse(obj._card_input_locked())
        self.assertEqual(obj.lock_history, [True, False])

    def test_reduced_motion_never_locks(self):
        obj = _fake_app()
        obj._reduce_motion = True
        rendered = []
        obj._transition_card("flip", lambda: rendered.append(1))
        self.assertEqual(rendered, [1])
        self.assertIsNone(obj._card_phase)
        self.assertFalse(obj._card_input_locked())
        self.assertEqual(obj.lock_history, [False])


class EntryGuards(unittest.TestCase):
    def test_study_entries_ignore_locked_phase(self):
        obj = _fake_app()
        obj._card_phase = "flip-out"
        obj.session = None
        obj.practice_kind = "normal"
        # None of these may touch the (absent) session or
        # raise while the swap is pending: buttons, keys and
        # the command palette all funnel through them.
        obj._grade(3)
        obj._reveal()
        obj._show_hint()
        obj._next_card()
        obj._check_typed()
        obj._speak("question")
        obj._answer_mc(0)
        obj._toggle_favorite()
        obj._undo_grade()
        obj._open_edit_card()
        obj._delete_current_card()

    def test_update_buttons_disables_study_input(self):
        start = APP.index("    def _update_buttons")
        body = APP[start:APP.index("    def _typing", start)]
        self.assertIn("locked = self._card_input_locked()", body)
        for needle in ("active and not locked",
                       "card is not None and not locked",
                       "session is not None and not locked"):
            self.assertIn(needle, body)


class MobileRevealCancel(unittest.TestCase):
    def _slice(self, start_marker, end_marker):
        start = MOBILE.index(start_marker)
        return MOBILE[start:MOBILE.index(end_marker, start)]

    def test_start_and_mode_switch_cancel_reveal(self):
        start = self._slice(
            "function start(jumpTo, keepKind, cardsOverride)",
            "function current()")
        self.assertIn("cancelRevealAnims();", start)
        slide = self._slice(
            "function slideForModeChange()",
            "let cardAdvanceAnim")
        self.assertIn(
            "if (direction) cancelRevealAnims();", slide)

    def test_hint_and_feedback_anims_tracked(self):
        self.assertIn("revealAnims.push(anim);", MOBILE)
        hint = self._slice(
            '$("hint").addEventListener',
            '$("next").addEventListener')
        self.assertIn("revealAnims.push(el.animate([", hint)

    def test_width_change_cancels_old_morph(self):
        self.assertIn("cancelRevealOnWidthChange", MOBILE)
        self.assertIn(
            "window.innerWidth === revealViewportWidth", MOBILE)


class VersionConsistent(unittest.TestCase):
    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
