"""v3.7.7 desktop smoothness: Tab order (header first, visual
order), minimal summary row, minimum-window sheet clamp,
adjust panel without horizontal scrolling, equal grade widths,
empty-deck copy, and auto-hiding styled scrollbars/Listbox.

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


class ClampAndScrollbarLogicTests(unittest.TestCase):
    def test_sheet_height_clamps_to_minimum_window(self):
        # Minimum main window 760x720: tall sheets fit inside it.
        for width, height in ((640, 760), (560, 720), (920, 1120),
                              (596, 916), (860, 780)):
            _w, h = app.clamp_sheet_size(
                width, height, 760, 720, 1400, 1200)
            self.assertLessEqual(h, 720 - 24, (width, height))
        # Small sheets keep their size; wide sheets keep width
        # on a large screen even from a minimum-size window.
        self.assertEqual(
            app.clamp_sheet_size(560, 420, 760, 720, 1400, 1200),
            (560, 420))
        self.assertEqual(
            app.clamp_sheet_size(920, 1120, 760, 720, 1400, 1200),
            (920, 696))
        # Screen caps both axes on a small display.
        w, h = app.clamp_sheet_size(920, 1120, 1040, 1000, 800, 600)
        self.assertLessEqual(w, 800 - 32)
        self.assertLessEqual(h, 600 - 48)

    def test_scrollbar_needed_only_on_overflow(self):
        self.assertFalse(app.scrollbar_needed(0.0, 1.0))
        self.assertFalse(app.scrollbar_needed("0", "1"))
        self.assertTrue(app.scrollbar_needed(0.0, 0.5))
        self.assertTrue(app.scrollbar_needed(0.5, 1.0))
        self.assertTrue(app.scrollbar_needed(None, None))

    def test_empty_deck_copy_distinct_from_no_deck(self):
        for lang in ("zh", "en"):
            empty = app.translate(lang, "empty_deck", files=1)
            self.assertIn("0", empty)
            self.assertNotEqual(empty, "empty_deck")
            self.assertNotEqual(
                empty, app.translate(lang, "no_deck"))
            loaded = app.translate(lang, "loaded", cards=0, files=1)
            self.assertIn("0", loaded)

    def test_adjust_has_no_horizontal_scroll_path(self):
        self.assertNotIn("xscrollcommand=self._adjust_hscrollbar",
                         SRC)
        self.assertNotIn("_adjust_canvas.xview_scroll", SRC)
        self.assertIn('uniform="grade"', SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV377Tests(unittest.TestCase):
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
        if a._adjust_open:
            a._toggle_adjust()
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000")
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.5)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._adjust_open:
            a._toggle_adjust()
        if a.language != "zh":
            a._on_language(0)
        a.geometry("1040x1000")
        a._flush_pending_saves()
        self.pump(0.3)

    def tab_chain(self):
        a = self.app
        chain, seen, widget = [], set(), a
        for _ in range(80):
            widget = widget.tk_focusNext()
            if widget is None or str(widget) in seen:
                break
            seen.add(str(widget))
            chain.append(widget)
        return chain

    def test_tab_order_header_first_visual_order(self):
        a = self.app
        # Grade once so undo joins the Tab order too.
        a._reveal()
        self.pump(0.7)
        a._grade(3)
        self.pump(0.7)
        chain = self.tab_chain()
        order = [a.btn_theme, a.seg_language, a.btn_new_card,
                 a.btn_more, a.btn_shortcuts, a.btn_favorite,
                 a.btn_undo, a.btn_reveal, a.btn_hint, a.btn_next,
                 a.btn_speak_q]
        positions = [chain.index(widget) for widget in order]
        self.assertEqual(positions, sorted(positions), positions)
        # Header really is first: nothing precedes the theme pill.
        self.assertIs(chain[0], a.btn_theme)

    def test_summary_row_icon_only_trio(self):
        a = self.app
        trio = [a.btn_shortcuts, a.btn_favorite, a.btn_undo]
        self.assertEqual(len({btn.winfo_width() for btn in trio}), 1)
        self.assertEqual(len({btn.winfo_height() for btn in trio}), 1)
        for btn in trio:
            self.assertEqual(btn._text, "")
            self.assertTrue(btn.accessible_name())
            self.assertEqual(btn._tooltip, btn.accessible_name())
        self.assertEqual(a.btn_shortcuts.accessible_name(),
                         "鍵盤快捷鍵")
        self.assertEqual(a.btn_undo.accessible_name(), "復原")
        # Names follow the language; sizes do not change.
        a._on_language(1)
        self.pump(0.4)
        self.assertEqual(a.btn_shortcuts.accessible_name(),
                         "Keyboard shortcuts")
        self.assertEqual(a.btn_undo.accessible_name(), "Undo")
        self.assertEqual(len({btn.winfo_width() for btn in trio}), 1)
        for btn in trio:
            self.assertEqual(btn._text, "")

    def test_grade_buttons_equal_width_at_minimum(self):
        a = self.app
        a.geometry("760x720")
        self.pump(0.5)
        for lang in (0, 1):
            if (a.language == "en") != bool(lang):
                a._on_language(lang)
                self.pump(0.4)
            a._start_session("fade")
            self.pump(0.4)
            a._reveal()
            self.pump(0.7)
            widths = [btn.winfo_width() for btn in a.grade_buttons]
            self.assertEqual(len(set(widths)), 1, widths)
            hint = [btn.winfo_width() for btn in
                    (a.btn_hint, a.btn_next, a.btn_speak_q,
                     a.btn_speak_a)]
            self.assertEqual(len(set(hint)), 1, hint)

    def test_adjust_panel_never_scrolls_horizontally(self):
        a = self.app
        a.geometry("760x720")
        self.pump(0.5)
        for lang in (0, 1):
            if (a.language == "en") != bool(lang):
                a._on_language(lang)
                self.pump(0.4)
            if not a._adjust_open:
                a._toggle_adjust()
                self.pump(0.5)
            self.assertFalse(a._adjust_hscrollbar.winfo_ismapped())
            self.assertEqual(a._adjust_canvas.xview(), (0.0, 1.0))
            canvas_w = a._adjust_canvas.winfo_width()
            for _frame, items in a._adjust_flow_rows:
                for widget, _gap, _shrink, _reserve in items:
                    self.assertLessEqual(
                        widget.winfo_x() + widget.winfo_width(),
                        canvas_w + 1,
                        (a.language, getattr(widget, "_text", ""),
                         widget.winfo_x(), widget.winfo_width(),
                         canvas_w))
            self.assertLessEqual(
                a.adjust_panel.winfo_x()
                + a.adjust_panel.winfo_width(),
                a.winfo_width())
            a._toggle_adjust()
            self.pump(0.2)

    def test_sheets_clamp_to_minimum_window(self):
        a = self.app
        a.geometry("760x720")
        self.pump(0.5)
        a._open_shortcuts()
        self.pump(0.5)
        window = a._shortcuts_dialog
        self.assertIsNotNone(window)
        self.assertLessEqual(window.winfo_height(), 720 - 24)
        self.assertGreaterEqual(window.winfo_rooty(), 0)
        while a._close_top_sheet():
            self.pump(0.2)
        a._open_more()
        self.pump(0.5)
        self.assertLessEqual(a._more_dialog.winfo_height(),
                             720 - 24)
        # Cancel stays visible inside the clamped sheet and is
        # last in the sheet's Tab order.
        close = a._more_close_btn
        self.assertTrue(close.winfo_ismapped())
        self.assertLessEqual(
            close.winfo_rooty() + close.winfo_height(),
            a._more_dialog.winfo_rooty()
            + a._more_dialog.winfo_height() + 1)
        chain, seen, widget = [], set(), a._more_dialog
        for _ in range(40):
            widget = widget.tk_focusNext()
            if widget is None or str(widget) in seen:
                break
            seen.add(str(widget))
            chain.append(widget)
        self.assertIs(chain[-1], close)
        while a._close_top_sheet():
            self.pump(0.2)
        a._open_stats_page()
        self.pump(0.5)
        self.assertLessEqual(a._stats_page_window.winfo_height(),
                             720 - 24)
        a._stats_page_window.destroy()
        self.pump(0.3)

    def test_empty_deck_vs_no_deck_copy(self):
        a = self.app
        empty = self.tmp / "empty.md"
        empty.write_text("# nothing here\n", encoding="utf-8")
        try:
            a._load([empty])
            self.pump(0.5)
            self.assertEqual(len(a.state.cards), 0)
            self.assertTrue(a.state.deck_paths)
            status = a.lbl_status.cget("text")
            self.assertIn("0", status)
            self.assertNotIn("尚未載入", status)
            card = a.txt_card.get("1.0", "end")
            self.assertIn("0", card)
            self.assertNotIn("尚未載入", card)
            # Truly nothing opened: the no-deck copy returns.
            a.state.cards = []
            a.state.deck_paths = []
            a.session = None
            a._refresh_status()
            a._render_current()
            self.pump(0.3)
            self.assertIn("尚未載入", a.lbl_status.cget("text"))
            self.assertIn("尚未載入",
                          a.txt_card.get("1.0", "end"))
        finally:
            a._load([self.deck])
            self.pump(0.5)

    def test_scrollbars_hide_when_content_fits(self):
        a = self.app
        a.geometry("760x720")
        self.pump(0.5)
        # Short card: no scrollbar; flat styled bar when needed.
        self.assertFalse(a.txt_card.vbar.winfo_ismapped())
        long_deck = self.tmp / "long.md"
        long_deck.write_text(
            "## " + "word " * 400 + "\n" + "ans " * 400 + "\n",
            encoding="utf-8")
        try:
            a._load([long_deck])
            self.pump(0.6)
            self.assertTrue(a.txt_card.vbar.winfo_ismapped())
            self.assertEqual(
                str(a.txt_card.vbar.cget("relief")), "flat")
            self.assertEqual(
                int(a.txt_card.vbar.cget("takefocus")), 0)
        finally:
            a._load([self.deck])
            self.pump(0.5)
        self.assertFalse(a.txt_card.vbar.winfo_ismapped())
        # Search listbox: few results fit, bar hides; selection
        # is the soft badge colour, not stock black/blue.
        a._open_search()
        self.pump(0.5)
        listbox = a._search_listbox
        scrollbars = [w for w in listbox.master.winfo_children()
                      if w.winfo_class() == "Scrollbar"]
        self.assertEqual(len(scrollbars), 1)
        self.assertFalse(scrollbars[0].winfo_ismapped())
        self.assertEqual(str(listbox.cget("selectbackground")),
                         app.COLORS["badge"])
        self.assertEqual(str(listbox.cget("activestyle")), "none")
        while a._close_top_sheet():
            self.pump(0.2)
        # Notice sheet: short body hides its bar, long shows it.
        a._show_notice("t", "short")
        self.pump(0.4)
        bars = [w for w in self._walk(a._notice_dialog)
                if w.winfo_class() == "Scrollbar"]
        self.assertTrue(bars)
        self.assertFalse(bars[0].winfo_ismapped())
        a._notice_dialog.destroy()
        self.pump(0.2)
        a._show_notice("t", "line\n" * 200)
        self.pump(0.4)
        bars = [w for w in self._walk(a._notice_dialog)
                if w.winfo_class() == "Scrollbar"]
        self.assertTrue(bars[0].winfo_ismapped())
        a._notice_dialog.destroy()
        self.pump(0.2)

    @staticmethod
    def _walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from GuiV377Tests._walk(child)


if __name__ == "__main__":
    unittest.main()
