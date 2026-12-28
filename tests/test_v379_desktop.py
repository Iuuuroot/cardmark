"""v3.7.9 desktop experience refinement: unified empty states,
search speed + keyboard flow (Enter/arrows, debounce, chunked
rendering), startup measurement with lazy fonts/icons, and a
global-shortcut vs sheet conflict sweep.  Only the Show-answer
button reveals.

Headless logic tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import flashdrill
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class SearchLogicTests(unittest.TestCase):
    def test_listbox_move_index_clamps_never_wraps(self):
        move = app.listbox_move_index
        self.assertIsNone(move(None, 1, 0))
        self.assertEqual(move(None, 1, 5), 0)
        self.assertEqual(move(None, -1, 5), 4)
        self.assertEqual(move(0, -1, 5), 0)
        self.assertEqual(move(4, 1, 5), 4)
        self.assertEqual(move(2, 10, 5), 4)
        self.assertEqual(move(2, -10, 5), 0)

    def test_card_list_line_cached_and_fresh_on_mutation(self):
        card = flashdrill.Card(
            question="Q ![x](a.png)", answer="A", tags=["t1"])
        self.assertEqual(app.card_list_line(card), "Q  →  A   #t1")
        self.assertEqual(
            app.card_list_line(card, include_tags=False), "Q  →  A")
        card.answer = "B"
        self.assertEqual(app.card_list_line(card), "Q  →  B   #t1")
        photo_only = flashdrill.Card(
            question="![x](a.png)", answer="A")
        self.assertTrue(app.card_list_line(photo_only).startswith("(image)"))

    def test_search_rendering_constants(self):
        self.assertGreaterEqual(app.SEARCH_DEBOUNCE_MS, 50)
        self.assertLessEqual(app.SEARCH_DEBOUNCE_MS, 200)
        self.assertGreaterEqual(app.SEARCH_RENDER_CHUNK, 100)
        # Chunked + debounced + bulk insert, not per-row inserts
        # on every keystroke.
        self.assertIn("SEARCH_RENDER_CHUNK", SRC)
        self.assertIn("schedule_refresh", SRC)
        self.assertNotIn('listbox.insert(\n                    "end", line', SRC)


class StartupLogicTests(unittest.TestCase):
    def test_estimate_text_width(self):
        cjk = app.estimate_text_width("顯示答案", ("x", 11))
        latin = app.estimate_text_width("Show", ("x", 11))
        self.assertGreater(cjk, latin)
        self.assertEqual(app.estimate_text_width("", ("x", 11)), 0)
        self.assertGreater(
            app.estimate_text_width("顯示答案顯示答案", ("x", 11)), cjk)

    def test_icon_geometry_and_secondary_cached(self):
        app._scaled_icon_cached.cache_clear()
        first = app.scaled_icon_primitives("search", 20)
        second = app.scaled_icon_primitives("search", 20)
        self.assertEqual(first, second)
        self.assertGreaterEqual(
            app._scaled_icon_cached.cache_info().hits, 1)
        # A live press scale still computes exact geometry.
        pressed = app.scaled_icon_primitives("search", 20, scale=0.9)
        self.assertNotEqual(first, pressed)
        self.assertGreaterEqual(
            app.contrast_ratio(
                app.icon_secondary("#55565a", "#f7f7f8"), "#f7f7f8"),
            3.0)

    def test_font_registration_once_per_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            font_dir = Path(tmp)
            shutil.copy(ROOT / "fonts" / "Inter-Regular.ttf",
                        font_dir / "Inter-Regular.ttf")
            calls = []
            real = app.bundled_font_paths

            def counted(path=None):
                calls.append(1)
                return real(path)

            with mock.patch.object(app, "bundled_font_paths", counted):
                first = app.register_bundled_fonts(font_dir=font_dir)
                if not first:
                    self.skipTest("font registration unavailable here")
                second = app.register_bundled_fonts(font_dir=font_dir)
            self.assertEqual(first, second)
            # Second call served from the process cache: the font
            # directory was not walked again.
            self.assertEqual(len(calls), 1)

    def test_startup_phases_declared(self):
        self.assertEqual(
            app.STARTUP_PHASES,
            ("fonts", "build", "language", "restore", "total"))
        self.assertIn("_startup_timings", SRC)
        self.assertIn("_ancestor_hidden", SRC)
        self.assertIn('"<Map>"', SRC)

    def test_empty_state_unified(self):
        self.assertEqual(app.EMPTY_STATE_BADGE, 48)
        self.assertEqual(app.EMPTY_STATE_ICON, 24)
        # One helper behind every empty surface.
        self.assertGreaterEqual(SRC.count("make_empty_state("), 6)
        for key in ("search_empty", "decks_empty", "folder_empty",
                    "folder_decks_empty"):
            self.assertIn(f'"{key}"', SRC)

    def test_rounded_entry_delegates_navigation_keys(self):
        for sequence in ("<Down>", "<Up>", "<KP_Enter>", "<Prior>",
                         "<Next>", "<Control-Home>"):
            self.assertTrue(any(
                sequence.startswith(prefix) for prefix in
                app.RoundedEntry._ENTRY_SEQUENCES), sequence)
        # Return submits also bind numpad Enter.
        self.assertIn('self.entry.bind("<KP_Enter>", func, add)', SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV379Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i} apple\nA{i}\n" for i in range(400)),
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
        if a._active_popover is not None:
            a._active_popover.close()
        if a._adjust_open:
            a._toggle_adjust()
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000")
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.6)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        if a._adjust_open:
            a._toggle_adjust()
        a._flush_pending_saves()
        self.pump(0.3)

    @staticmethod
    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from GuiV379Tests.walk(child)

    def empty_states(self, root):
        return [w for w in self.walk(root)
                if getattr(w, "_empty_state", False)]

    # -- search speed + keyboard flow -------------------------------
    def test_search_chunked_arrows_and_enter_flush(self):
        a = self.app
        a._open_search()
        self.pump(0.5)
        entry, listbox = a._search_entry, a._search_listbox
        # First screenful only, however large the deck.
        self.assertEqual(len(a._search_results), 400)
        self.assertEqual(a._search_rendered, app.SEARCH_RENDER_CHUNK)
        self.assertEqual(listbox.size(), app.SEARCH_RENDER_CHUNK)
        self.assertEqual(listbox.curselection(), (0,))
        # The sheet opens with the keyboard in the search field,
        # not on the sheet window (pending-focus grab bug).
        self.assertIs(a.focus_get(), entry.entry)
        self.pump(0.2)
        entry.entry.event_generate("<Down>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (1,))
        entry.entry.event_generate("<Next>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (11,))
        entry.entry.event_generate("<Prior>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (1,))
        entry.entry.event_generate("<Control-End>")
        self.pump(0.3)
        self.assertEqual(listbox.curselection(), (399,))
        self.assertEqual(a._search_rendered, 400)
        entry.entry.event_generate("<Up>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (398,))
        # Typing is debounced: results stay put until it fires…
        entry.delete(0, "end")
        entry.insert(0, "Q42 apple")
        entry.entry.event_generate("<KeyRelease>")
        self.pump(0.03)
        self.assertEqual(len(a._search_results), 400)
        # …but Enter flushes first and jumps to the typed match.
        entry.entry.event_generate("<Return>")
        self.pump(0.5)
        self.assertIsNone(a._search_dialog)
        self.assertEqual(a.session.current.question, "Q42 apple")
        self.assertFalse(a.session.revealed)

    def test_search_unchanged_query_keeps_selection(self):
        a = self.app
        a._open_search()
        self.pump(0.5)
        entry, listbox = a._search_entry, a._search_listbox
        entry.focus_set()
        for _ in range(5):
            entry.entry.event_generate("<Down>")
            self.pump(0.1)
        self.assertEqual(listbox.curselection(), (5,))
        # Modifier/arrow KeyRelease with an unchanged query must
        # not rebuild the list and reset the selection to 0.
        entry.entry.event_generate("<KeyRelease>")
        self.pump(0.3)
        self.assertEqual(listbox.curselection(), (5,))

    def test_search_empty_state_unified(self):
        a = self.app
        a._open_search()
        self.pump(0.5)
        entry = a._search_entry
        entry.insert(0, "zzzz-no-match")
        entry.entry.event_generate("<KeyRelease>")
        self.pump(0.4)
        empty = a._search_empty_frame
        self.assertTrue(empty.winfo_ismapped())
        self.assertFalse(a._search_listbox.winfo_ismapped())
        self.assertEqual(empty._empty_icon,
                         app.CONTROL_ICONS["search"])
        self.assertEqual(empty._empty_label.cget("text"),
                         a._t("search_empty"))
        self.assertIn("0", a._search_hint_label.cget("text"))
        # Enter on an empty result is a no-op, sheet stays open.
        entry.entry.event_generate("<Return>")
        self.pump(0.3)
        self.assertIsNotNone(a._search_dialog)
        # Clearing the query brings the list back.
        entry.delete(0, "end")
        entry.entry.event_generate("<KeyRelease>")
        self.pump(0.4)
        self.assertFalse(empty.winfo_ismapped())
        self.assertTrue(a._search_listbox.winfo_ismapped())
        self.assertEqual(len(a._search_results), 400)

    def test_browser_arrows_shift_extend_and_empty(self):
        a = self.app
        a._open_browser()
        self.pump(0.5)
        entry, listbox = a._browser_entry, a._browser_listbox
        self.assertEqual(a._browser_rendered, app.SEARCH_RENDER_CHUNK)
        self.assertEqual(len(a._browser_cards), 400)
        entry.focus_set()
        self.pump(0.2)
        entry.entry.event_generate("<Down>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (0,))
        entry.entry.event_generate("<Shift-Down>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (0, 1))
        entry.entry.event_generate("<Down>")
        self.pump(0.2)
        self.assertEqual(listbox.curselection(), (2,))
        # Empty state, same unified block.
        entry.delete(0, "end")
        entry.insert(0, "zzzz-no-match")
        entry.entry.event_generate("<KeyRelease>")
        self.pump(0.4)
        self.assertTrue(a._browser_empty_frame.winfo_ismapped())
        self.assertEqual(a._browser_empty_frame._empty_icon,
                         app.CONTROL_ICONS["browser"])
        entry.delete(0, "end")
        entry.insert(0, "Q399")
        entry.entry.event_generate("<Return>")
        self.pump(0.5)
        self.assertIsNone(a._browser_dialog)
        self.assertEqual(a.session.current.question, "Q399 apple")

    def test_decks_and_folders_empty_unified(self):
        a = self.app
        saved_paths = list(a.state.deck_paths)
        saved_settings = dict(a.settings)
        try:
            a.state.deck_paths = []
            a.settings.pop("favorite_decks", None)
            a.settings.pop("deck_history", None)
            a._open_decks()
            self.pump(0.5)
            states = self.empty_states(a._decks_dialog)
            self.assertEqual(len(states), 1)
            self.assertEqual(states[0]._empty_icon,
                             app.CONTROL_ICONS["decks"])
            self.assertEqual(states[0]._empty_text,
                             a._t("decks_empty"))
            while a._close_top_sheet():
                self.pump(0.2)
            a.settings["folders"] = []
            a._open_folders()
            self.pump(0.5)
            states = self.empty_states(a._folders_dialog)
            self.assertEqual(len(states), 1)
            self.assertEqual(states[0]._empty_icon,
                             app.CONTROL_ICONS["folders"])
        finally:
            a.state.deck_paths = saved_paths
            a.settings.clear()
            a.settings.update(saved_settings)

    # -- startup measurement + lazy fit ------------------------------
    def test_startup_timings_and_lazy_hidden_fit(self):
        a = self.app
        timings = a._startup_timings
        self.assertEqual(set(timings), set(app.STARTUP_PHASES))
        for value in timings.values():
            self.assertGreaterEqual(value, 0)
        self.assertGreaterEqual(timings["total"], timings["fonts"])
        self.assertEqual(app.LAST_STARTUP_TIMINGS, timings)
        # Hidden grade/adjust labels defer exact measurement…
        # (relabel while hidden: earlier tests may have mapped
        # them once already in this shared app)
        a.grade_buttons[0].configure(text=a.grade_buttons[0]._text)
        a.btn_stats.configure(text=a.btn_stats._text)
        self.assertTrue(a.grade_buttons[0]._fit_dirty)
        self.assertTrue(a.btn_stats._fit_dirty)
        self.assertFalse(a.btn_new_card._fit_dirty)
        # …exact fit lands when they map.
        a._reveal()
        self.pump(0.7)
        self.assertFalse(a.grade_buttons[0]._fit_dirty)
        a._toggle_adjust()
        self.pump(0.5)
        self.assertTrue(a.btn_stats.winfo_ismapped())
        self.assertFalse(a.btn_stats._fit_dirty)
        a._toggle_adjust()
        self.pump(0.3)

    # -- shortcut vs sheet conflicts ---------------------------------
    def test_sheet_blocks_adjust_wheel_and_image_paste(self):
        a = self.app
        a._toggle_adjust()
        self.pump(0.4)
        a._open_more()
        self.pump(0.5)

        class Wheel:
            delta = -120
            num = 5
            widget = a._more_dialog

        # Wheel over the sheet must not scroll adjust behind it,
        # and Ctrl+V must not stack the photo sheet over More.
        self.assertIsNone(a._adjust_wheel(Wheel()))
        a.focus_set()
        self.pump(0.2)
        self.assertIsNone(a._on_paste_key())
        self.assertIsNone(a._photo_dialog)

    def test_popover_ctrl_search_dismisses_menu_first(self):
        a = self.app
        a._show_image_menu()
        self.pump(0.4)
        popover = a._active_popover
        self.assertIsNotNone(popover)
        popover.event_generate("<Control-f>")
        self.pump(0.5)
        self.assertIsNone(a._active_popover)
        self.assertIsNotNone(a._search_dialog)

    def test_ctrl_f_inside_search_refocuses_and_selects(self):
        a = self.app
        a._open_search()
        self.pump(0.5)
        entry = a._search_entry
        entry.insert(0, "apple")
        a._search_listbox.focus_set()
        self.pump(0.2)
        a._search_listbox.event_generate("<Control-f>")
        self.pump(0.3)
        self.assertIs(a.focus_get(), entry.entry)
        self.assertTrue(entry.entry.selection_present())
        self.assertEqual(entry.get(), "apple")

    def test_plain_keys_in_sheet_do_not_reveal_or_grade(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        a._open_search()
        self.pump(0.5)
        a._search_listbox.focus_set()
        self.pump(0.2)
        for sequence in ("<space>", "<KeyPress-1>", "<KeyPress-f>"):
            a._search_listbox.event_generate(sequence)
            self.pump(0.2)
        self.assertFalse(a.session.revealed)
        self.assertIsNotNone(a._search_dialog)

    def test_kp_enter_activates_button_and_controls(self):
        a = self.app
        a.btn_shortcuts.focus_set()
        self.pump(0.2)
        a.btn_shortcuts.event_generate("<KP_Enter>")
        self.pump(0.5)
        self.assertIsNotNone(a._shortcuts_dialog)
        while a._close_top_sheet():
            self.pump(0.2)
        # Switch Left/Right set the value, dropdown steps it —
        # neither leaks to the global next-card shortcut.
        var = app.tk.BooleanVar(value=False)
        switch = app.IOSSwitch(a, a.animator, text="x", variable=var)
        switch.pack()
        dropdown = app.RoundedDropdown(a, a)
        dropdown.configure(values=["a", "b", "c"])
        picked = []
        dropdown.bind("<<ComboboxSelected>>",
                      lambda _e: picked.append(dropdown.current()))
        dropdown.pack()
        self.pump(0.3)
        before = a.session.index
        switch.focus_set()
        switch.event_generate("<Right>")
        self.pump(0.2)
        self.assertTrue(var.get())
        switch.event_generate("<Left>")
        self.pump(0.2)
        self.assertFalse(var.get())
        dropdown.focus_set()
        dropdown.event_generate("<Right>")
        self.pump(0.2)
        self.assertEqual(dropdown.current(), 1)
        self.assertEqual(picked, [1])
        self.assertEqual(a.session.index, before)
        switch.destroy()
        dropdown.destroy()
        self.pump(0.2)


if __name__ == "__main__":
    unittest.main()
