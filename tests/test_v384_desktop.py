"""v3.8.4 desktop accessibility & motion completeness.

Locked here: reduced motion honours the OS setting (and the
env override) on top of the in-app switch, the Animator lands
instantly and never raises/strands when reduced — including
when it switches on mid-flight — high-DPI logical-pixel
scaling is quantised to the Windows steps and frames the
point-sized type (control heights, menu/More rows, sheet and
window geometry, dashboard rows, hairline/focus weights),
every dashboard click target has a keyboard path that can
never reveal the card, one Esc hierarchy dismisses the
topmost surface only (summary/stats overlays included), and
no pointer target is shorter than the 36px hit floor.  Only
the Show-answer button (or a fresh Space press on it)
reveals.

Headless logic tests always run; GUI tests run under Xvfb/a
real display and skip cleanly without one.
"""
import os
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class ReduceMotionResolveTests(unittest.TestCase):
    def test_env_wins_both_ways(self):
        resolve = app.resolve_reduce_motion
        self.assertTrue(resolve(False, "1", False))
        self.assertTrue(resolve(False, "reduce", None))
        self.assertFalse(resolve(True, "0", True))
        self.assertFalse(resolve(True, "off", True))

    def test_setting_or_system(self):
        resolve = app.resolve_reduce_motion
        self.assertTrue(resolve(True, None, False))
        # OS asked for reduced motion: switch off cannot undo it.
        self.assertTrue(resolve(False, None, True))
        self.assertFalse(resolve(False, None, False))
        self.assertFalse(resolve(False, "junk", None))

    def test_parsers(self):
        self.assertTrue(app.parse_gnome_animations("false"))
        self.assertFalse(app.parse_gnome_animations("true"))
        self.assertIsNone(app.parse_gnome_animations("maybe"))
        self.assertTrue(app.parse_macos_reduce_motion("1"))
        self.assertFalse(app.parse_macos_reduce_motion("0"))
        self.assertIsNone(app.parse_macos_reduce_motion(""))
        self.assertIsNone(app.parse_flag(None))

    def test_system_probe_injected_runner(self):
        def gnome(cmd):
            self.assertEqual(cmd[0], "gsettings")
            return types.SimpleNamespace(returncode=0,
                                         stdout="false\n")
        self.assertTrue(app.system_reduce_motion(
            platform="linux", runner=gnome))

        def mac(cmd):
            self.assertEqual(cmd[0], "defaults")
            return types.SimpleNamespace(returncode=0, stdout="1\n")
        self.assertTrue(app.system_reduce_motion(
            platform="darwin", runner=mac))

        def missing(cmd):
            return types.SimpleNamespace(returncode=1, stdout="")
        self.assertIsNone(app.system_reduce_motion(
            platform="linux", runner=missing))

        def boom(cmd):
            raise OSError("no gsettings")
        self.assertIsNone(app.system_reduce_motion(
            platform="linux", runner=boom))


class AnimatorReducedTests(unittest.TestCase):
    def make(self, reduced):
        root = types.SimpleNamespace(
            after=lambda ms, cb: "after-id")
        return app.Animator(root, clock=lambda: 100.0,
                            reduce_motion=reduced)

    def test_reduced_settle_never_raises_and_fires_done(self):
        animator = self.make(lambda: True)
        done = []

        def bad_update(_value):
            raise RuntimeError("dead widget")

        # Used to propagate into the button press that asked.
        animator.animate("k", 0.0, 1.0, 300, app.IOS_EASE,
                         bad_update,
                         on_done=lambda: done.append(1))
        animator.spring_to("s", 0.0, 1.0, bad_update,
                           on_done=lambda: done.append(2))
        self.assertEqual(done, [1, 2])
        self.assertFalse(animator.is_running("k"))
        self.assertFalse(animator.is_running("s"))

    def test_broken_probe_fails_safe_to_instant(self):
        def broken():
            raise RuntimeError("probe died")
        animator = self.make(broken)
        seen = []
        animator.animate("k", 0.0, 5.0, 300, app.IOS_EASE,
                         seen.append)
        self.assertEqual(seen, [5.0])

    def test_mid_flight_toggle_settles_next_tick(self):
        state = {"reduced": False}
        animator = self.make(lambda: state["reduced"])
        seen, done = [], []
        animator.spring_to("k", 0.0, 10.0, seen.append,
                           on_done=lambda: done.append(1))
        self.assertTrue(animator.is_running("k"))
        state["reduced"] = True
        animator._tick()
        self.assertEqual(seen[-1], 10.0)
        self.assertEqual(done, [1])
        self.assertFalse(animator.is_running("k"))


class DpiScaleTests(unittest.TestCase):
    def test_windows_steps(self):
        # tk scaling is px/pt: 96dpi -> 1.333, 125% -> 1.667,
        # 150% -> 2.0, 175% -> 2.333, 200% -> 2.667.
        self.assertEqual(app.dpi_scale(96 / 72, env={}), 1.0)
        self.assertEqual(app.dpi_scale(120 / 72, env={}), 1.25)
        self.assertEqual(app.dpi_scale(144 / 72, env={}), 1.5)
        self.assertEqual(app.dpi_scale(168 / 72, env={}), 1.75)
        self.assertEqual(app.dpi_scale(192 / 72, env={}), 2.0)

    def test_quantised_and_clamped(self):
        # 100dpi X display stays 1.0, never a 4% inflation.
        self.assertEqual(app.dpi_scale(100 / 72, env={}), 1.0)
        self.assertEqual(app.dpi_scale(72 / 72, env={}), 1.0)
        self.assertEqual(app.dpi_scale(400 / 72, env={}), 2.0)
        self.assertEqual(app.dpi_scale(None, env={}), 1.0)
        self.assertEqual(app.dpi_scale("junk", env={}), 1.0)
        self.assertEqual(app.dpi_scale(float("nan"), env={}), 1.0)

    def test_env_override(self):
        self.assertEqual(
            app.dpi_scale(96 / 72,
                          env={"CARDMARK_UI_SCALE": "1.5"}), 1.5)
        self.assertEqual(
            app.dpi_scale(96 / 72,
                          env={"CARDMARK_UI_SCALE": "junk"}), 1.0)

    def test_scaled_geometry_tokens(self):
        self.assertEqual(app.scaled_px(48, 1.25), 60)
        self.assertEqual(app.scaled_px(48, 1.5), 72)
        self.assertEqual(app.scaled_px(1040, 1.5), 1560)
        self.assertEqual(app.scaled_px(760, 1.25), 950)
        # Hit floor: 32px trio -> 36 logical, scaled after.
        self.assertEqual(app.hit_height(32, 1.0), 36)
        self.assertEqual(app.hit_height(32, 1.5), 54)
        self.assertEqual(app.hit_height(52, 1.5), 78)
        self.assertEqual(app.hairline_w(1.0), 1.0)
        self.assertEqual(app.hairline_w(1.5), 1.5)
        self.assertEqual(app.focus_ring_w(1.5),
                         app.FOCUS_RING_W * 1.5)

    def test_dpi_awareness_declared_before_root(self):
        self.assertIn("enable_dpi_awareness()", SRC)
        self.assertIn("SetProcessDpiAwarenessContext", SRC)
        # Non-Windows is a clean no-op.
        self.assertFalse(app.enable_dpi_awareness("linux"))


class KeyboardLogicTests(unittest.TestCase):
    def test_dashboard_region_cycle_skips_collapsed(self):
        rects = {"plan": (0, 0, 100, 40), "cover": (0, 50, 40, 90),
                 "start": (60, 50, 160, 90)}
        step = app.dashboard_region_step
        self.assertEqual(step(None, 1, rects), "plan")
        self.assertEqual(step("plan", 1, rects), "cover")
        self.assertEqual(step("cover", 1, rects), "start")
        self.assertEqual(step("start", 1, rects), "plan")
        self.assertEqual(step("plan", -1, rects), "start")
        compact = dict(rects, plan=(0, 0, 0, 0))
        self.assertEqual(step(None, 1, compact), "cover")
        self.assertEqual(step("start", 1, compact), "cover")
        self.assertIsNone(step(None, 1, {
            name: (0, 0, 0, 0) for name in app.DASHBOARD_REGIONS}))
        # No rects yet (first frame): reading order still works.
        self.assertEqual(step(None, 1, {}), "plan")

    def test_esc_hierarchy(self):
        layer = app.esc_layer
        self.assertEqual(layer(popover=True, sheet=True,
                               summary=True), "popover")
        self.assertEqual(layer(sheet=True, summary=True), "sheet")
        self.assertEqual(layer(summary=True, adjust=True),
                         "summary")
        self.assertEqual(layer(stats=True, adjust=True), "stats")
        self.assertEqual(layer(adjust=True, toast=True), "adjust")
        self.assertEqual(layer(toast=True), "toast")
        self.assertIsNone(layer())


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV384Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(16)),
            encoding="utf-8")
        cls.app = app.FlashdrillApp(
            state=app.AppState(stats_file=cls.tmp / "stats.json"),
            settings_file=cls.tmp / "settings.json")
        cls.app.geometry("1040x1000+0+0")
        cls.app._load([cls.deck])
        cls.app._start_session("fade")
        cls.pump(0.8)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.app.destroy()
        except Exception:
            pass
        app.apply_theme("light")
        app.set_ui_scale(1.0)
        app.KEY_REPEAT_GUARD.clear()

    @classmethod
    def pump(cls, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            cls.app.update()
            time.sleep(0.01)

    def setUp(self):
        a = self.app
        app.KEY_REPEAT_GUARD.clear()
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        if a._adjust_open:
            a._toggle_adjust()
        if a._summary_open:
            a._hide_summary()
        if a._stats_open:
            a._toggle_stats()
        a.geometry("1040x1000+0+0")
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.5)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        if a._adjust_open:
            a._toggle_adjust()
        if a._summary_open:
            a._hide_summary()
        app.KEY_REPEAT_GUARD.clear()
        a.geometry("1040x1000+0+0")
        a._flush_pending_saves()
        self.pump(0.2)

    def fake_key(self, keysym, widget=None, char="", state=0):
        return types.SimpleNamespace(
            widget=widget if widget is not None else self.app,
            keysym=keysym, char=char, state=state)

    # -- hit targets / tab order ----------------------------------
    def test_hit_floor_and_tab_order(self):
        a = self.app
        for btn in (a.btn_shortcuts, a.btn_favorite, a.btn_undo,
                    a.btn_more, a.btn_new_card, a.btn_reveal):
            self.assertGreaterEqual(btn.winfo_height(),
                                    app.MIN_HIT_H, btn)
        # Tab walk: header -> toolbar -> summary trio ->
        # dashboard -> reveal -> hint row, as drawn.
        seen, widget = [], a
        for _ in range(30):
            widget = widget.tk_focusNext()
            if widget is None or widget in seen:
                break
            seen.append(widget)
        self.assertIn(a.dashboard, seen)
        self.assertLess(seen.index(a.btn_more),
                        seen.index(a.dashboard))
        self.assertLess(seen.index(a.dashboard),
                        seen.index(a.btn_reveal))
        for widget in seen:
            if isinstance(widget, app.AnimatedButton):
                self.assertGreaterEqual(widget.winfo_height(),
                                        app.MIN_HIT_H)

    def test_dashboard_keyboard_never_reveals(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        a.dashboard.focus_set()
        self.pump(0.2)
        self.assertTrue(a._dashboard_focused)
        self.assertEqual(a._dashboard_region, "plan")
        self.assertTrue(a.dashboard.find_withtag("dash-focus"))
        a.dashboard.event_generate("<Right>", when="now")
        self.pump(0.1)
        self.assertEqual(a._dashboard_region, "cover")
        a.dashboard.event_generate("<Right>", when="now")
        self.pump(0.1)
        self.assertEqual(a._dashboard_region, "start")
        # Space activates the region (today session), and the
        # held repeat landing on the window cannot reveal.
        a.dashboard.event_generate("<space>", when="now")
        self.pump(0.4)
        self.assertFalse(a.session.revealed)
        result = a._on_shortcut_key(
            self.fake_key("space", char=" "))
        self.assertEqual(result, "break")
        self.assertFalse(a.session.revealed)
        a._on_key_release(self.fake_key("space"))

    def test_listbox_rows_meet_hit_floor(self):
        a = self.app
        a._open_search()
        self.pump(0.6)
        box = a._search_listbox.bbox(0)
        self.assertIsNotNone(box)
        # WCAG 2.5.8 minimum target height for list rows.
        self.assertGreaterEqual(box[3], 24)
        a._close_top_sheet()
        self.pump(0.3)

    # -- Esc hierarchy ---------------------------------------------
    def test_esc_dismisses_summary_then_nothing(self):
        a = self.app
        a.session.index = len(a.session.cards) - 1
        a._reveal()
        self.pump(0.3)
        a._grade(3)
        self.pump(0.8)
        self.assertTrue(a._summary_open)
        result = a._on_shortcut_key(self.fake_key("Escape"))
        self.assertEqual(result, "break")
        a._on_key_release(self.fake_key("Escape"))
        self.pump(0.4)
        self.assertFalse(a._summary_open)
        # Nothing left (toast cleared): Esc is a no-op, not a
        # window close.
        a._cancel_after(a._flash_after)
        a._flash_after = None
        a._toast_queue = []
        a._hide_toast()
        self.assertIsNone(
            a._on_shortcut_key(self.fake_key("Escape")))

    def test_esc_summary_before_adjust_behind_it(self):
        a = self.app
        a._toggle_adjust()
        self.pump(0.3)
        a._summary_open = True
        a._on_shortcut_key(self.fake_key("Escape"))
        a._on_key_release(self.fake_key("Escape"))
        self.pump(0.3)
        self.assertFalse(a._summary_open)
        self.assertTrue(a._adjust_open)
        a._on_shortcut_key(self.fake_key("Escape"))
        a._on_key_release(self.fake_key("Escape"))
        self.pump(0.3)
        self.assertFalse(a._adjust_open)

    def test_esc_dismisses_toast_last(self):
        a = self.app
        a._flash_summary("測試訊息")
        self.pump(0.2)
        self.assertEqual(a._toast_text, "測試訊息")
        a._on_shortcut_key(self.fake_key("Escape"))
        self.pump(0.2)
        self.assertEqual(a._toast_text, "")

    # -- reduced motion in the app ---------------------------------
    def test_system_reduce_motion_forces_switch(self):
        a = self.app
        old_system = a._reduce_motion_system
        old_env = a._reduce_motion_env
        try:
            a._reduce_motion_system = True
            a._reduce_motion_env = None
            a.var_reduce.set(False)
            a._on_reduce_motion()
            # Stored preference is the user's, effective state
            # still follows the OS and the switch snaps back.
            self.assertFalse(a.settings["reduce_motion"])
            self.assertTrue(a._reduce_motion)
            self.assertTrue(a.var_reduce.get())
            # Animator lands instantly under the forced state.
            seen = []
            a.animator.animate("v384-probe", 0.0, 7.0, 300,
                               app.IOS_EASE, seen.append)
            self.assertEqual(seen, [7.0])
        finally:
            a._reduce_motion_system = old_system
            a._reduce_motion_env = old_env
            a.var_reduce.set(False)
            a._on_reduce_motion()
            self.pump(0.2)

    # -- high DPI ----------------------------------------------------
    def test_ui_scale_150_frames_controls_and_sheets(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ,
                             {"CARDMARK_UI_SCALE": "1.5"}):
            scaled = app.FlashdrillApp(
                state=app.AppState(stats_file=tmp / "s.json"),
                settings_file=tmp / "settings.json")
        try:
            self.assertEqual(scaled._dpi_scale, 1.5)
            self.assertEqual(app.UI_SCALE, 1.5)
            scaled.update_idletasks()
            # Window/minimum, toolbar, reveal, dashboard all
            # grew by the same logical factor.
            self.assertEqual(scaled.minsize(),
                             (app.scaled_px(760, 1.5),
                              app.scaled_px(720, 1.5)))
            self.assertEqual(scaled.btn_more.winfo_height(),
                             app.hit_height(38, 1.5))
            self.assertEqual(scaled.btn_reveal.winfo_height(),
                             app.hit_height(52, 1.5))
            self.assertEqual(scaled.btn_shortcuts.winfo_height(),
                             app.hit_height(32, 1.5))
            self.assertEqual(scaled.seg_language.winfo_height(),
                             app.hit_height(38, 1.5))
            self.assertEqual(scaled.sw_reduce.winfo_height(),
                             app.hit_height(36, 1.5))
            self.assertGreaterEqual(
                scaled.dashboard.winfo_height(),
                app.scaled_px(148, 1.5))
            # Popover rows are 72 device px, not a clipped 48.
            items = [("項目", "checkmark", "", lambda: None)]
            pop = app.RoundedPopover(scaled, scaled.btn_more,
                                     items)
            scaled.update_idletasks()
            rects = pop._row_rects(1.0)
            self.assertEqual(rects[0][4], 72.0)
            pop.close()
            # More rows + sheet geometry scale together.
            scaled._open_more()
            end = time.time() + 0.6
            while time.time() < end:
                scaled.update()
                time.sleep(0.01)
            self.assertTrue(scaled._more_buttons)
            self.assertEqual(
                scaled._more_buttons[0][1].winfo_height(),
                app.scaled_px(scaled.MORE_ROW_H, 1.5))
            while scaled._close_top_sheet():
                pass
        finally:
            try:
                scaled.destroy()
            except Exception:
                pass
            app.set_ui_scale(1.0)
            self.pump(0.2)


if __name__ == "__main__":
    unittest.main()
