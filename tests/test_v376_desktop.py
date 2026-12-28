"""v3.7.6 desktop smoothness: Animator interruption, reveal
scroll, IOSSwitch no-op command, focus/tooltip/accessible names,
debounced dashboard/stats saves.

Headless logic tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import os
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class FakeRoot:
    def __init__(self):
        self.pending = {}
        self._next_id = 0

    def after(self, _ms, callback):
        self._next_id += 1
        self.pending[self._next_id] = callback
        return self._next_id

    def after_cancel(self, ident):
        self.pending.pop(ident, None)


class AnimatorInterruptTests(unittest.TestCase):
    def setUp(self):
        self.now = [0.0]
        self.root = FakeRoot()
        self.animator = app.Animator(
            self.root, clock=lambda: self.now[0])

    def pump(self, seconds, step=1 / 120):
        end = self.now[0] + seconds
        while self.now[0] < end:
            self.now[0] = min(end, self.now[0] + step)
            callbacks = list(self.root.pending.values())
            self.root.pending.clear()
            for callback in callbacks:
                callback()

    def test_tween_to_spring_interrupt_keeps_value_and_done(self):
        seen, done = [], []
        self.animator.animate(
            "k", 0.0, 100.0, 320, app.IOS_EASE, seen.append,
            on_done=lambda: done.append("tween"))
        self.pump(0.1)
        mid = seen[-1]
        self.assertGreater(mid, 0.0)
        # spring_to with a stale start must not snap back to it.
        self.animator.spring_to(
            "k", 0.0, 0.0, seen.append, stiffness=300.0,
            damping=31.0, epsilon=0.01,
            on_done=lambda: done.append("spring"))
        self.pump(0.01)
        self.assertLess(abs(seen[-1] - mid), 5.0)
        self.pump(1.5)
        self.assertEqual(seen[-1], 0.0)
        # Neither on_done was lost; oldest fires first, once each.
        self.assertEqual(done, ["tween", "spring"])

    def test_spring_to_tween_interrupt_keeps_value_and_done(self):
        seen, done = [], []
        self.animator.spring_to(
            "k", 0.0, 200.0, seen.append, stiffness=300.0,
            damping=31.0, epsilon=0.05,
            on_done=lambda: done.append("spring"))
        self.pump(0.08)
        mid = seen[-1]
        self.assertGreater(mid, 0.0)
        # animate() interrupting a spring continues from the live
        # value + velocity, never from the passed start (999).
        self.animator.animate(
            "k", 999.0, 0.0, 320, app.IOS_EASE, seen.append,
            on_done=lambda: done.append("tween"))
        self.pump(0.01)
        # Momentum carries it a little further before turning —
        # continuity, not a snap to 999 or 0.
        self.assertLess(abs(seen[-1] - mid), 15.0)
        self.assertGreater(seen[-1], mid)
        self.pump(1.5)
        self.assertEqual(seen[-1], 0.0)
        self.assertEqual(done, ["spring", "tween"])

    def test_rapid_retargets_chain_every_done_once(self):
        seen, done = [], []
        for target in (100.0, 0.0, 100.0, 0.0):
            self.animator.animate(
                "k", 0.0, target, 320, app.IOS_EASE, seen.append,
                on_done=lambda t=target: done.append(t))
            self.pump(0.03)
        self.pump(1.5)
        self.assertEqual(seen[-1], 0.0)
        self.assertEqual(done, [100.0, 0.0, 100.0, 0.0])

    def test_reduced_motion_interrupt_fires_old_and_new_done(self):
        animator = app.Animator(self.root, clock=lambda: self.now[0])
        seen, done = [], []
        animator.animate("k", 0.0, 100.0, 320, app.IOS_EASE,
                         seen.append,
                         on_done=lambda: done.append("old"))
        self.pump(0.05)
        animator._reduce_motion = lambda: True
        animator.animate("k", 0.0, 5.0, 320, app.IOS_EASE,
                         seen.append,
                         on_done=lambda: done.append("new"))
        self.assertEqual(seen[-1], 5.0)
        self.assertEqual(done, ["old", "new"])

    def test_broken_on_update_still_fires_done(self):
        done = []

        def boom(_value):
            raise RuntimeError("dead widget")

        self.animator.animate("bad", 0.0, 1.0, 100, app.IOS_EASE,
                              boom, on_done=lambda: done.append(1))
        seen = []
        self.animator.animate("good", 0.0, 10.0, 100, app.IOS_EASE,
                              seen.append)
        self.pump(0.5)
        self.assertEqual(done, [1])
        self.assertEqual(seen[-1], 10.0)


class SwitchCommitTests(unittest.TestCase):
    def make_switch(self, value):
        switch = object.__new__(app.IOSSwitch)
        switch._value = value
        switch.calls = []
        switch.command = lambda: switch.calls.append(1)
        switch.get = lambda: switch._value
        switch.set = lambda v, animate=True: setattr(
            switch, "_value", bool(v))
        return switch

    def test_unchanged_value_does_not_fire_command(self):
        switch = self.make_switch(False)
        self.assertFalse(switch._commit(False, old_value=False))
        self.assertEqual(switch.calls, [])
        self.assertFalse(switch._value)

    def test_changed_value_fires_command_once(self):
        switch = self.make_switch(False)
        self.assertTrue(switch._commit(True, old_value=False))
        self.assertEqual(switch.calls, [1])
        self.assertTrue(switch._value)


class IconAndSourceTests(unittest.TestCase):
    def test_speak_answer_icon_distinct_from_question(self):
        self.assertNotEqual(app.CONTROL_ICONS["speak_answer"],
                            app.CONTROL_ICONS["speak_question"])
        self.assertIn(app.CONTROL_ICONS["speak_answer"], app.ICONS)

    def test_reveal_scrolls_to_label_not_end(self):
        self.assertIn("_scroll_to_answer_label", SRC)
        self.assertIn("\\0mark:answer_label", SRC)
        self.assertNotIn('self.txt_card.see("end")', SRC)

    def test_create_folder_none_at_limit_is_handled(self):
        # v3.7.6: create_folder returns (folders, None) at
        # MAX_FOLDERS; the dialog must check before folder["id"]
        # and tell the user instead of crashing / closing.
        create = SRC.split("def create():")[1] \
            .split("AnimatedButton(")[0]
        self.assertIn("if folder is None:", create)
        self.assertLess(create.index("if folder is None:"),
                        create.index('folder["id"]'))
        self.assertIn('"folder_limit"', create)
        self.assertIn("flashdrill.MAX_FOLDERS", create)
        for lang in ("zh", "en"):
            text = app.translate(lang, "folder_limit", n=50)
            self.assertIn("50", text)
            self.assertNotEqual(text, "folder_limit")

    def test_scrollbars_takefocus_zero(self):
        for chunk in SRC.split("tk.Scrollbar(")[1:]:
            self.assertIn("takefocus=0", chunk.split(")")[0])
        for chunk in SRC.split(".vbar.configure(")[1:]:
            self.assertIn("takefocus=0", chunk.split(")")[0])


class DeferredSaveTests(unittest.TestCase):
    def test_appstate_deferred_save_and_flush(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            state = app.AppState(stats_file=path)
            scheduled = []
            state.deferred_save = lambda: scheduled.append(1)
            state.stats = {"a": {"right": 1}}
            state.save_stats()
            state.save_stats()
            self.assertEqual(len(scheduled), 2)
            self.assertFalse(path.exists())  # nothing written yet
            state.flush_stats()
            self.assertTrue(path.exists())
            self.assertIn('"right":1',  # core compact separators
                          path.read_text(encoding="utf-8"))

    def test_appstate_without_hook_writes_synchronously(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            state = app.AppState(stats_file=path)
            state.save_stats()
            self.assertTrue(path.exists())


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV376Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(10)),
            encoding="utf-8")
        cls.app = app.FlashdrillApp(
            state=app.AppState(stats_file=cls.tmp / "stats.json"),
            settings_file=cls.tmp / "settings.json")
        cls.app._load([cls.deck])
        cls.pump(0.6)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.app.destroy()
        except Exception:
            pass
        app.apply_theme("light")

    @classmethod
    def pump(cls, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            cls.app.update()
            time.sleep(0.01)

    def setUp(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a._start_session("fade")
        self.pump(0.5)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a.language != "zh":
            a._on_language(0)
        a._flush_pending_saves()
        self.pump(0.3)

    def test_rapid_next_does_not_snap_back(self):
        a = self.app
        start_index = a.session.index
        for _ in range(5):
            before = (a._card_fade, a._card_dx, a._card_scale)
            a._next_card()
            after = (a._card_fade, a._card_dx, a._card_scale)
            # The press itself must not snap any channel back to
            # its reset value; motion redirects from live values.
            for old, new in zip(before, after):
                self.assertAlmostEqual(old, new, places=6)
            self.pump(0.03)
        self.pump(1.2)
        self.assertEqual(a.session.index, start_index + 5)
        self.assertEqual(
            (a._card_fade, a._card_dx, a._card_scale),
            (1.0, 0.0, 1.0))
        self.assertIsNone(a._card_phase)
        # The visible card is the latest one, not a stale swap.
        self.assertIn(f"Q{start_index + 5}",
                      a.txt_card.get("1.0", "end"))

    def test_reveal_scrolls_to_answer_label_question_visible(self):
        a = self.app
        long_deck = self.tmp / "long.md"
        question = " ".join(
            f"question sentence {i} with several words here"
            for i in range(60))
        answer = " ".join(
            f"answer sentence {i} with several words here"
            for i in range(60))
        long_deck.write_text(
            f"## {question}\n{answer}\n\n## Q2\nA2\n",
            encoding="utf-8")
        try:
            a._load([long_deck])
            self.pump(0.6)
            a._reveal()
            self.pump(0.9)
            self.assertIn("answer_label", a.txt_card.mark_names())
            box = a.txt_card.bbox("answer_label")
            self.assertIsNotNone(box, "answer label not visible")
            height = a.txt_card.winfo_height()
            # Label parked in the upper-middle, not at the bottom.
            self.assertGreater(box[1], height * 0.1)
            self.assertLess(box[1], height * 0.65)
            top, bottom = a.txt_card.yview()
            self.assertGreater(top, 0.0)       # scrolled down
            self.assertLess(bottom, 1.0)       # not see("end")
            # Question tail still visible above the label: the
            # text at the top of the viewport precedes the label.
            top_index = a.txt_card.index("@40,12")
            self.assertTrue(
                a.txt_card.compare(top_index, "<",
                                   "answer_label"))
        finally:
            a._load([self.deck])
            self.pump(0.6)

    def test_switch_drag_back_to_same_side_no_command(self):
        a = self.app
        switch = a.sw_shuffle
        original = switch.command
        calls = []
        switch.command = lambda: calls.append(1)
        try:
            switch.set(False, animate=False)
            self.pump(0.2)
            w = switch.winfo_width()
            # Press on the track, drag left, release on the same
            # (off) side: value unchanged, command must not fire.
            switch.event_generate("<ButtonPress-1>", x=w - 26, y=18)
            self.pump(0.1)
            switch.event_generate("<B1-Motion>", x=w - 44, y=18)
            self.pump(0.1)
            switch.event_generate(
                "<ButtonRelease-1>", x=w - 44, y=18)
            self.pump(0.4)
            self.assertFalse(switch.get())
            self.assertEqual(calls, [])
            # A plain tap toggles and fires exactly once.
            switch.event_generate("<ButtonPress-1>", x=w - 26, y=18)
            self.pump(0.05)
            switch.event_generate(
                "<ButtonRelease-1>", x=w - 26, y=18)
            self.pump(0.4)
            self.assertTrue(switch.get())
            self.assertEqual(calls, [1])
        finally:
            switch.command = original
            switch.set(False, animate=False)
            self.pump(0.2)

    def test_disabled_buttons_and_scrollbars_leave_tab_order(self):
        a = self.app
        self.assertEqual(int(a.btn_reveal.cget("takefocus")), 1)
        a._reveal()
        self.pump(0.7)
        # Reveal is now disabled: out of the Tab order.
        self.assertEqual(a.btn_reveal._state, "disabled")
        self.assertEqual(int(a.btn_reveal.cget("takefocus")), 0)
        for btn in a.grade_buttons:
            self.assertEqual(int(btn.cget("takefocus")), 1)
        self.assertEqual(int(a.txt_card.vbar.cget("takefocus")), 0)
        self.assertEqual(
            int(a._adjust_scrollbar.cget("takefocus")), 0)
        self.assertEqual(
            int(a._adjust_hscrollbar.cget("takefocus")), 0)
        # Disabling the focused button releases focus.
        a.btn_hint.configure(state="normal")
        a.btn_hint.focus_force()
        self.pump(0.15)
        a.btn_hint.configure(state="disabled")
        self.pump(0.1)
        self.assertIsNot(a.focus_get(), a.btn_hint)
        self.assertEqual(int(a.btn_hint.cget("takefocus")), 0)
        a._update_buttons()

    def test_icon_only_tooltip_and_accessible_names(self):
        a = self.app
        buttons = [a.btn_hint, a.btn_next, a.btn_speak_q,
                   a.btn_speak_a]
        names = [btn.accessible_name() for btn in buttons]
        self.assertTrue(all(names), names)
        self.assertEqual(len(set(names)), 4, names)
        for btn in buttons:
            self.assertEqual(btn._text, "")
            self.assertEqual(btn._tooltip, btn.accessible_name())
        self.assertNotEqual(a.btn_speak_q._icon, a.btn_speak_a._icon)
        # Names follow the language switch.
        a._on_language(1)
        self.pump(0.4)
        self.assertEqual(a.btn_speak_a.accessible_name(),
                         "Read answer")
        self.assertEqual(a.btn_speak_q.accessible_name(),
                         "Read question")
        a._on_language(0)
        self.pump(0.4)
        self.assertEqual(a.btn_speak_a.accessible_name(), "朗讀答案")
        # Hover shows the tooltip; leaving hides it.
        a.btn_next.event_generate("<Enter>")
        self.pump(0.7)
        self.assertIsNotNone(a.btn_next._tooltip_window)
        a.btn_next.event_generate("<Leave>")
        self.pump(0.15)
        self.assertIsNone(a.btn_next._tooltip_window)

    def test_stats_and_settings_saves_debounce(self):
        a = self.app
        flushes = []
        original_flush = a.state.flush_stats
        a.state.flush_stats = lambda: (
            flushes.append(1), original_flush())[1]
        try:
            for _ in range(5):
                a.state.save_stats()
            self.assertTrue(a._stats_dirty)
            self.assertEqual(flushes, [])  # nothing written yet
            self.pump(0.8)
            self.assertEqual(flushes, [1])  # coalesced to one
            self.assertFalse(a._stats_dirty)
            # Grading also defers the write off the grade frame.
            a._reveal()
            self.pump(0.7)
            flushes.clear()
            a._grade(3)
            self.assertEqual(flushes, [])
            self.assertTrue(a._stats_dirty)
            self.pump(0.9)
            self.assertEqual(flushes, [1])
        finally:
            a.state.flush_stats = original_flush
            a._flush_pending_saves()

    def test_dashboard_redraw_coalesces(self):
        a = self.app
        self.pump(0.3)  # drain any pending idle redraw
        draws = []
        a._draw_dashboard_now = lambda: draws.append(1)
        try:
            for _ in range(6):
                a._draw_dashboard()
            self.assertEqual(draws, [])
            self.pump(0.3)
            self.assertEqual(draws, [1])
        finally:
            del a._draw_dashboard_now
            a._draw_dashboard()
            self.pump(0.3)


if __name__ == "__main__":
    unittest.main()
