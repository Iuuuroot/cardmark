"""v3.8.3 desktop interaction parity & micro-polish.

Locked here: one focus ring + hover tempo on every custom
control (segmented / switch / entry / dropdown / listbox rows
/ dashboard strip had no hover; entry + Text fields rang a
different colour), popovers follow a window move, close on
resize, flip above a low anchor and never leave the window,
open sheets clamp back on screen, toasts queue behind a
minimum dwell (urgent preempts, duplicates coalesce, width
never jumps), and the keyboard rulebook matches core/mobile:
fullwidth folds to ASCII, Shift+letter and Ctrl+Shift combos
are not plain shortcuts, Super/AltGr do not leak, IME/dead
keys resolve to nothing, and one physical press is one
action — holding Space on a popover row can never reveal
the card behind it.  Only the Show-answer button (or a fresh
Space press) reveals.

Headless logic tests always run; GUI tests run under Xvfb/a
real display and skip cleanly without one.
"""
import os
import tempfile
import time
import types
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class KeyboardRulebookTests(unittest.TestCase):
    def test_fullwidth_folds_to_ascii_twins(self):
        self.assertEqual(app.fold_fullwidth_key("１２３４"), "1234")
        self.assertEqual(app.fold_fullwidth_key("ａｂｃｄ"), "abcd")
        self.assertEqual(app.fold_fullwidth_key("／？＊"), "/?*")
        self.assertEqual(app.fold_fullwidth_key("\u3000"), " ")
        self.assertEqual(
            app.normalize_shortcut_key("space", "\u3000"), " ")
        self.assertEqual(
            app.normalize_shortcut_key("ideographic_space", ""),
            " ")
        self.assertEqual(
            app.normalize_shortcut_key("", "３"), "3")

    def test_compose_and_dead_keys_resolve_to_nothing(self):
        for keysym in ("Multi_key", "dead_grave", "dead_acute",
                       "Mode_switch", "ISO_Level3_Shift"):
            self.assertEqual(
                app.normalize_shortcut_key(keysym, ""), "")

    def test_modifier_masks(self):
        self.assertEqual(
            app.shortcut_modifiers(0),
            {"shift": False, "ctrl": False,
             "alt": False, "meta": False})
        # Caps Lock (0x2) is not Shift: Caps+N still works.
        self.assertFalse(app.shortcut_modifiers(0x2)["shift"])
        self.assertTrue(app.shortcut_modifiers(0x1)["shift"])
        self.assertTrue(app.shortcut_modifiers(0x4)["ctrl"])
        self.assertTrue(app.shortcut_modifiers(0x8)["alt"])
        self.assertTrue(app.shortcut_modifiers(0x80)["alt"])
        self.assertTrue(app.shortcut_modifiers(0x40)["meta"])

    def test_shift_letter_is_not_the_plain_shortcut(self):
        act = app.desktop_shortcut_action
        self.assertIsNone(act("N", shift=True))
        self.assertIsNone(act("H", shift=True))
        self.assertIsNone(act("U", shift=True))
        # Listed Shift actions and Shift symbols still work.
        self.assertEqual(act("R", shift=True), "read_slow")
        self.assertEqual(act("T", shift=True), "theme")
        self.assertEqual(act("L", shift=True), "language")
        self.assertEqual(act("?", shift=True), "shortcuts")
        self.assertEqual(act("*", shift=True), "starred")
        # Caps Lock reports shift=False with an uppercase char.
        self.assertEqual(act("N"), "next")
        # v3.10.525: Shift+Space is scroll-up, not the plain
        # Space reveal (named-key twin of this rule).
        self.assertIsNone(act(" ", shift=True))
        self.assertEqual(act(" "), "reveal")

    def test_ctrl_shift_and_meta_rules(self):
        act = app.desktop_shortcut_action
        self.assertIsNone(act("z", ctrl=True, shift=True))
        self.assertIsNone(act("n", ctrl=True, shift=True))
        self.assertIsNone(act("f", ctrl=True, shift=True))
        self.assertEqual(act("/", ctrl=True, shift=True),
                         "shortcuts")
        self.assertEqual(act("z", ctrl=True), "undo")
        # v3.10.473: meta is Cmd only on macOS; Win/Super
        # combos belong to the OS everywhere else.
        self.assertEqual(
            act("z", meta=True, platform="darwin"), "undo")
        self.assertIsNone(act("z", meta=True,
                              platform="win32"))
        self.assertIsNone(act("n", alt=True))
        self.assertIsNone(act(" ", alt=True))

    def test_fullwidth_and_typing_through_the_rulebook(self):
        act = app.desktop_shortcut_action
        key = app.normalize_shortcut_key("", "\u3000")
        self.assertEqual(act(key), "reveal")
        self.assertIsNone(act(key, typing=True))
        self.assertEqual(
            act(app.normalize_shortcut_key("", "３")), "grade_3")
        self.assertEqual(
            act(app.normalize_shortcut_key("", "ｂ"),
                options_visible=True), "option_1")
        self.assertIsNone(act("B", shift=True,
                              options_visible=True))


class RepeatGuardTests(unittest.TestCase):
    def test_one_physical_press_is_one_action(self):
        guard = app.KeyRepeatGuard()
        self.assertFalse(guard.press("space", now=100.0))
        self.assertTrue(guard.press("space", now=100.5))
        self.assertTrue(guard.press("space", now=100.55))
        guard.release("space")
        self.assertFalse(guard.press("space", now=100.6))
        # A different key is a different press.
        self.assertFalse(guard.press("3", now=100.6))

    def test_stale_hold_expires_and_modifiers_ignored(self):
        guard = app.KeyRepeatGuard()
        self.assertFalse(guard.press("n", now=0.0))
        # Release lost to a focus change: never muted forever.
        self.assertFalse(guard.press("n", now=5.0))
        self.assertFalse(guard.press("Shift_L", now=5.0))
        self.assertFalse(guard.press("Shift_L", now=5.1))
        self.assertFalse(guard.press("", now=5.1))
        guard.clear()
        self.assertFalse(guard.press("n", now=5.2))


class AnchoringTests(unittest.TestCase):
    def test_popover_below_anchor_by_default(self):
        x, y = app.popover_origin(100, 60, 80, 36, 300, 200,
                                  1040, 1000, 18)
        self.assertEqual((x, y), (82, 86))

    def test_popover_flips_above_a_low_anchor(self):
        x, y = app.popover_origin(100, 920, 80, 36, 300, 200,
                                  1040, 1000, 18)
        self.assertLess(y + 200, 920 + 18)
        self.assertGreaterEqual(y, 4)

    def test_popover_never_leaves_the_window(self):
        for anchor in ((0, 0), (1000, 0), (0, 980), (1000, 980)):
            x, y = app.popover_origin(
                anchor[0], anchor[1], 80, 36, 300, 200,
                1040, 1000, 18)
            self.assertGreaterEqual(x, 4)
            self.assertGreaterEqual(y, 4)
            self.assertLessEqual(x + 300, 1040 - 4 + 300)
            self.assertLessEqual(y, 1000 - 200 - 4)

    def test_clamp_window_position(self):
        self.assertEqual(
            app.clamp_window_position(5000, -50, 600, 400,
                                      1280, 1024),
            (680, 0))
        self.assertEqual(
            app.clamp_window_position(100, 100, 600, 400,
                                      1280, 1024),
            (100, 100))
        # Larger than the screen pins to the origin.
        self.assertEqual(
            app.clamp_window_position(300, 300, 2000, 2000,
                                      1280, 1024),
            (0, 0))


class ToastQueueLogicTests(unittest.TestCase):
    def test_enqueue_coalesces_and_caps(self):
        queue = app.toast_enqueue([], "甲", "info")
        queue = app.toast_enqueue(queue, "甲", "info")
        self.assertEqual(queue, [("甲", "info")])
        for text in ("乙", "丙", "丁", "戊"):
            queue = app.toast_enqueue(queue, text, "info")
        self.assertEqual(len(queue), app.TOAST_QUEUE_MAX)
        self.assertEqual(queue[-1], ("戊", "info"))

    def test_one_focus_ring_everywhere(self):
        self.assertNotIn('outline=COLORS["teal"]', SRC)
        self.assertNotIn('highlightcolor=COLORS["accent"]', SRC)
        self.assertIn("focus_ring_color()", SRC)
        self.assertIn("FOCUS_RING_W", SRC)
        self.assertIn("attach_listbox_hover(listbox)", SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV383Tests(unittest.TestCase):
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
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000+0+0")
        a._mode_index = 0
        a.seg_mode.select(0, animate=False)
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.5)
        a._flush_pending_saves()
        self.clear_toast()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        if a._adjust_open:
            a._toggle_adjust()
        self.clear_toast()
        app.KEY_REPEAT_GUARD.clear()
        a.geometry("1040x1000+0+0")
        a._flush_pending_saves()
        self.pump(0.2)

    def clear_toast(self):
        a = self.app
        a._cancel_after(a._flash_after)
        a._flash_after = None
        a._toast_queue = []
        a._hide_toast()

    def fake_key(self, keysym, widget=None, char="", state=0):
        return types.SimpleNamespace(
            widget=widget if widget is not None else self.app,
            keysym=keysym, char=char, state=state)

    # -- focus / hover -------------------------------------------
    def test_segmented_switch_entry_dropdown_hover(self):
        a = self.app
        a._toggle_adjust()  # seg/switch/dropdown live in there
        self.pump(0.6)
        seg = a.seg_mode
        self.assertTrue(seg.winfo_ismapped())
        rects = app.segment_rects(seg.winfo_width(),
                                  len(seg.options))
        x, w = rects[1]
        seg.event_generate("<Motion>", x=int(x + w / 2), y=19,
                           when="now")
        self.pump(0.3)
        self.assertEqual(seg._hover_index, 1)
        self.assertGreater(seg._hover_t, 0.5)
        seg.event_generate("<Leave>", when="now")
        self.pump(0.35)
        self.assertLess(seg._hover_t, 0.1)

        switch = a.sw_shuffle
        switch.event_generate("<Enter>", when="now")
        self.pump(0.3)
        self.assertGreater(switch._hover_t, 0.5)
        switch.event_generate("<Leave>", when="now")
        self.pump(0.35)
        self.assertLess(switch._hover_t, 0.1)

        dropdown = a.cmb_tag
        dropdown.event_generate("<Enter>", when="now")
        self.pump(0.3)
        self.assertGreater(dropdown._hover, 0.5)
        dropdown.event_generate("<Leave>", when="now")
        self.pump(0.35)
        self.assertLess(dropdown._hover, 0.1)
        a._toggle_adjust()
        self.pump(0.4)

        a._open_search()
        self.pump(0.6)
        entry = a._search_entry
        entry.event_generate("<Enter>", when="now")
        self.pump(0.1)
        self.assertTrue(entry._hovered)
        entry.event_generate("<Leave>", x=-5, y=-5, when="now")
        self.pump(0.1)
        self.assertFalse(entry._hovered)
        a._close_top_sheet()
        self.pump(0.3)

    def test_tab_focus_ring_state_on_controls(self):
        a = self.app
        a._toggle_adjust()
        self.pump(0.6)
        for widget in (a.seg_mode, a.sw_shuffle, a.cmb_tag):
            widget.focus_set()
            self.pump(0.15)
            self.assertTrue(widget._focused, widget)
        a._toggle_adjust()
        self.pump(0.4)
        a._open_search()
        self.pump(0.6)
        self.assertTrue(a._search_entry._focused)
        a._close_top_sheet()
        self.pump(0.3)
        self.assertEqual(app.focus_ring_color(),
                         app.COLORS["teal"])

    def test_disabled_button_drops_hover(self):
        a = self.app
        a.btn_hint._hover = 1.0
        a.btn_hint.configure(state="disabled")
        self.assertEqual(a.btn_hint._hover, 0.0)
        a._update_buttons()

    def test_search_listbox_row_hover(self):
        a = self.app
        a._open_search()
        self.pump(0.6)
        listbox = a._search_listbox
        self.assertGreater(listbox.size(), 0)
        box = listbox.bbox(0)
        self.assertIsNotNone(box)
        listbox.event_generate(
            "<Motion>", x=box[0] + 20,
            y=box[1] + box[3] // 2, when="now")
        self.pump(0.15)
        hover_bg = listbox.itemcget(0, "background")
        self.assertNotEqual(hover_bg, app.COLORS["card"])
        listbox.event_generate("<Leave>", when="now")
        self.pump(0.15)
        self.assertEqual(listbox.itemcget(0, "background"),
                         app.COLORS["card"])
        a._close_top_sheet()
        self.pump(0.3)

    def test_dashboard_hover_matches_click_targets(self):
        a = self.app
        a._draw_dashboard(force=True)
        self.pump(0.3)
        box = a._today_rects["plan"]
        self.assertGreater(box[2], box[0])
        a.dashboard.event_generate(
            "<Motion>", x=int((box[0] + box[2]) / 2),
            y=int((box[1] + box[3]) / 2), when="now")
        self.pump(0.15)
        self.assertEqual(a._dashboard_hover, "plan")
        self.assertEqual(str(a.dashboard.cget("cursor")),
                         "hand2")
        self.assertTrue(a.dashboard.find_withtag("dash-hover"))
        a.dashboard.event_generate("<Leave>", when="now")
        self.pump(0.15)
        self.assertIsNone(a._dashboard_hover)
        self.assertFalse(a.dashboard.find_withtag("dash-hover"))

    # -- popover / sheet anchoring --------------------------------
    def test_popover_follows_move_closes_on_resize(self):
        a = self.app
        items = [(f"項目{i}", "checkmark", "", lambda: None)
                 for i in range(3)]
        pop = app.RoundedPopover(a, a.btn_open, items)
        self.pump(0.4)
        root_before = (pop.winfo_rootx(), pop.winfo_rooty())
        a.geometry("1040x1000+24+0")
        self.pump(0.4)
        self.assertFalse(pop._closed)
        self.assertEqual(pop.winfo_rootx() - root_before[0], 24)
        a.geometry("900x900+24+0")
        self.pump(0.4)
        self.assertTrue(pop._closed)
        self.assertIsNone(a._active_popover)

    def test_popover_flips_above_low_anchor(self):
        a = self.app
        anchor = app.tk.Frame(a, width=80, height=36,
                              bg=app.COLORS["bg"])
        anchor.place(x=100, y=940)
        self.pump(0.2)
        items = [(f"項目{i}", "checkmark", "", lambda: None)
                 for i in range(3)]
        pop = app.RoundedPopover(a, anchor, items)
        self.pump(0.4)
        self.assertLessEqual(
            pop.winfo_y() + pop.winfo_height(),
            anchor.winfo_y() + int(app.MENU_SHADOW))
        pop.close()
        anchor.destroy()

    def test_popover_menu_keys_and_shift_combo(self):
        a = self.app
        items = [(f"項目{i}", "checkmark", "", lambda: None)
                 for i in range(12)]
        pop = app.RoundedPopover(a, a.btn_open, items)
        self.pump(0.4)
        pop.event_generate("<End>", when="now")
        self.pump(0.15)
        self.assertEqual(pop.hover, 11)
        pop.event_generate("<Home>", when="now")
        self.pump(0.15)
        self.assertEqual(pop.hover, 0)
        pop.event_generate("<Next>", when="now")
        self.pump(0.15)
        self.assertGreater(pop.hover, 0)
        # Shift+T reaches the app over a live popover: menu
        # dismisses first, theme flips (was swallowed).
        theme_before = a.theme
        pop.event_generate("<Shift-T>", when="now")
        self.pump(0.6)
        self.assertTrue(pop._closed)
        self.assertNotEqual(a.theme, theme_before)
        a._toggle_theme()
        self.pump(0.6)

    def test_open_sheet_clamps_back_on_screen(self):
        a = self.app
        a._open_shortcuts()
        self.pump(0.6)
        sheet = a._shortcuts_dialog
        self.assertIsNotNone(sheet)
        sheet.geometry("+5000+5000")
        self.pump(0.3)
        size = a._window_size
        a._on_window_resize(types.SimpleNamespace(
            widget=a, width=size[0], height=size[1]))
        self.pump(0.3)
        self.assertLessEqual(
            sheet.winfo_rootx() + sheet.winfo_width(),
            a.winfo_screenwidth())
        self.assertLessEqual(
            sheet.winfo_rooty() + sheet.winfo_height(),
            a.winfo_screenheight())
        a._close_top_sheet()
        self.pump(0.3)

    def test_tooltip_dismisses_when_window_moves(self):
        a = self.app
        a.btn_next.event_generate("<Enter>", when="now")
        self.pump(0.7)
        self.assertIsNotNone(a.btn_next._tooltip_window)
        a.geometry("1040x1000+24+0")
        self.pump(0.4)
        self.assertIsNone(a.btn_next._tooltip_window)

    # -- toast queue ----------------------------------------------
    def test_toast_queue_dwell_order_and_dismiss(self):
        a = self.app
        a._flash_summary("第一則訊息")
        a._flash_summary("第二則訊息比較長一點")
        a._flash_summary("第三則")
        a._flash_summary("第三則")  # duplicate coalesces
        self.pump(0.15)
        self.assertEqual(a._toast_text, "第一則訊息")
        self.assertEqual(len(a._toast_queue), 2)
        # Summary line already shows the newest message.
        self.assertEqual(a.lbl_summary.cget("text"), "第三則")
        first_width = a._toast_width
        self.pump(1.0)
        self.assertEqual(a._toast_text, "第二則訊息比較長一點")
        self.assertGreaterEqual(a._toast_width, first_width)
        second_width = a._toast_width
        a._dismiss_toast()  # click: next pill at once
        self.pump(0.15)
        self.assertEqual(a._toast_text, "第三則")
        # Width never jumps narrower inside one burst.
        self.assertEqual(a._toast_width, second_width)
        self.assertTrue(a._toast.winfo_ismapped())

    def test_toast_urgent_preempts_queue(self):
        a = self.app
        a._flash_summary("一般訊息")
        a._flash_summary("排隊訊息")
        self.pump(0.15)
        self.assertEqual(len(a._toast_queue), 1)
        a._flash_summary("儲存失敗", kind="error")
        self.pump(0.15)
        self.assertEqual(a._toast_text, "儲存失敗")
        self.assertEqual(a._toast_kind, "error")
        self.assertEqual(a._toast_queue, [])

    # -- keyboard --------------------------------------------------
    def test_fullwidth_space_reveals_shift_n_does_not_skip(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        a._on_shortcut_key(self.fake_key("space", char="\u3000"))
        self.pump(0.6)
        self.assertTrue(a.session.revealed)
        a._on_key_release(self.fake_key("space"))
        index = a.session.index
        a._on_shortcut_key(
            self.fake_key("N", char="N", state=0x1))
        self.pump(0.3)
        self.assertEqual(a.session.index, index)
        a._on_key_release(self.fake_key("N"))
        a._on_shortcut_key(self.fake_key("n", char="n"))
        self.pump(0.6)
        self.assertEqual(a.session.index, index + 1)
        a._on_key_release(self.fake_key("n"))

    def test_repeat_grade_suppressed_until_release(self):
        a = self.app
        a._reveal()
        self.pump(0.3)
        index = a.session.index
        a._on_shortcut_key(self.fake_key("3", char="3"))
        self.pump(0.3)
        self.assertEqual(a.session.index, index + 1)
        a._reveal()
        self.pump(0.3)
        # Same physical press still held: no second grade.
        result = a._on_shortcut_key(self.fake_key("3", char="3"))
        self.pump(0.3)
        self.assertEqual(result, "break")
        self.assertEqual(a.session.index, index + 1)
        self.assertTrue(a.session.revealed)
        a._on_key_release(self.fake_key("3"))
        a._on_shortcut_key(self.fake_key("3", char="3"))
        self.pump(0.6)
        self.assertEqual(a.session.index, index + 2)

    def test_held_space_on_popover_never_reveals(self):
        a = self.app
        items = [("項目", "checkmark", "", lambda: None)]
        pop = app.RoundedPopover(a, a.btn_open, items)
        self.pump(0.3)
        pop.event_generate("<space>", when="now")
        self.pump(0.3)
        self.assertTrue(pop._closed)
        self.assertFalse(a.session.revealed)
        # Auto-repeat of the same held Space lands on the main
        # window: still not a reveal.
        result = a._on_shortcut_key(
            self.fake_key("space", char=" "))
        self.pump(0.3)
        self.assertEqual(result, "break")
        self.assertFalse(a.session.revealed)
        # A fresh press after release is the button's twin.
        a._on_key_release(self.fake_key("space"))
        a._on_shortcut_key(self.fake_key("space", char=" "))
        self.pump(0.6)
        self.assertTrue(a.session.revealed)

    def test_segmented_and_dropdown_repeat_guard(self):
        a = self.app
        a._toggle_adjust()
        self.pump(0.6)
        a.seg_mode.focus_set()
        self.pump(0.15)
        a.seg_mode.event_generate("<space>", when="now")
        self.pump(0.15)
        self.assertIn("space", app.KEY_REPEAT_GUARD._held)
        self.assertFalse(a.session.revealed)
        a._on_key_release(self.fake_key("space"))
        # Holding Space on the dropdown opens once; the repeat
        # after the popover closes does not reopen it.
        dropdown = a.cmb_tag
        dropdown.focus_set()
        self.pump(0.15)
        dropdown.event_generate("<space>", when="now")
        self.pump(0.4)
        self.assertIsNotNone(dropdown._popover)
        dropdown._popover.close()
        self.pump(0.2)
        dropdown.focus_set()
        self.pump(0.15)
        dropdown.event_generate("<space>", when="now")
        self.pump(0.3)
        self.assertIsNone(dropdown._popover)
        a._on_key_release(self.fake_key("space"))
        dropdown.event_generate("<space>", when="now")
        self.pump(0.4)
        self.assertIsNotNone(dropdown._popover)
        dropdown._popover.close()
        self.pump(0.2)

    def test_fullwidth_in_typing_field_stays_typing(self):
        a = self.app
        entry = a.ent_typed.entry
        result = a._on_shortcut_key(
            self.fake_key("", widget=entry, char="３"))
        self.assertIsNone(result)
        self.assertFalse(a.session.revealed)
        result = a._on_shortcut_key(
            self.fake_key("space", widget=entry, char="\u3000"))
        self.assertIsNone(result)
        self.assertFalse(a.session.revealed)


if __name__ == "__main__":
    unittest.main()
