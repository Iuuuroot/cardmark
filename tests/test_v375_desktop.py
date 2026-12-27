"""v3.7.5 desktop fixes: More sheet geometry/scroll/modal,
language + theme sheet sync/reopen, segmented-control keys,
_text_width caching, More chip colours.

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

# The 16 More rows, in order (label_key, icon_key).
MORE_ROWS = (
    ("decks", "decks"), ("search", "search"),
    ("folders", "folders"), ("import_deck", "import_deck"),
    ("image", "image"), ("more_open_folder", "folder_open"),
    ("load_examples", "load_examples"),
    ("import_csv", "import_csv"),
    ("import_quizlet", "import_quizlet"),
    ("more_export_csv", "export_csv"),
    ("more_export_anki", "export_anki"),
    ("more_start", "start"), ("adjust", "adjust"),
    ("stats", "stats"), ("check", "check"),
    ("shortcuts_title", "shortcuts"),
)


def contrast_vs_white(hex_colour):
    def channel(value):
        value = int(value, 16) / 255.0
        return value / 12.92 if value <= 0.03928 \
            else ((value + 0.055) / 1.055) ** 2.4
    red, green, blue = (channel(hex_colour[i:i + 2])
                        for i in (1, 3, 5))
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    return 1.05 / (luminance + 0.05)


class ChipColourTests(unittest.TestCase):
    def test_every_more_row_has_a_chip(self):
        for _label_key, icon_key in MORE_ROWS:
            self.assertIn(icon_key, app.MORE_CHIP_COLORS, icon_key)

    def test_folder_open_key_not_open_folder(self):
        # The row's icon_key is "folder_open"; the old
        # "open_folder" key left that row without a chip.
        self.assertIn("folder_open", app.MORE_CHIP_COLORS)
        self.assertNotIn("open_folder", app.MORE_CHIP_COLORS)

    def test_examples_chip_contrast(self):
        # White glyph on the examples chip must clear 4.5:1
        # (the old #ffd60a was ~1.4:1).
        self.assertGreaterEqual(
            contrast_vs_white(app.MORE_CHIP_COLORS["load_examples"]),
            4.5)


class SegmentedStepTests(unittest.TestCase):
    def make_segment(self, selected):
        seg = object.__new__(app.SegmentedControl)
        seg.options = ["a", "b", "c"]
        seg.selected = selected
        seg.calls = []
        seg.select = seg.calls.append
        return seg

    def test_left_at_first_does_not_wrap(self):
        seg = self.make_segment(0)
        self.assertEqual(seg._step(-1), "break")
        self.assertEqual(seg.calls, [])

    def test_right_at_last_does_not_wrap(self):
        seg = self.make_segment(2)
        self.assertEqual(seg._step(1), "break")
        self.assertEqual(seg.calls, [])

    def test_middle_steps_normally(self):
        seg = self.make_segment(1)
        self.assertEqual(seg._step(-1), "break")
        self.assertEqual(seg._step(1), "break")
        self.assertEqual(seg.calls, [0, 2])

    def test_space_return_bindings_break(self):
        self.assertIn('self.bind("<space>", lambda _e: "break")',
                      SRC)
        self.assertIn('self.bind("<Return>", lambda _e: "break")',
                      SRC)


class TextWidthCacheTests(unittest.TestCase):
    def test_lru_cache_wired(self):
        self.assertIn("lru_cache", SRC)
        self.assertTrue(hasattr(app._text_width, "cache_info"))
        self.assertTrue(hasattr(app._text_width, "cache_clear"))


class MoreSheetSourceTests(unittest.TestCase):
    def test_explicit_card_height_and_row_height(self):
        # RoundedPanel pack_propagate(False) + height=0 collapsed
        # the grouped cards to 1 px; the card height is explicit.
        self.assertIn("MORE_ROW_H = 52", SRC)
        self.assertIn(
            "height=20 + len(items) * (self.MORE_ROW_H + 4)", SRC)

    def test_modal_sheet_stack_tokens(self):
        for token in ("_register_sheet", "_close_top_sheet",
                      "window.grab_set()",
                      "_sync_open_sheets_language",
                      "sync_language=self._sync_more_language",
                      "reopen=self._open_more"):
            self.assertIn(token, SRC, token)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV375Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        deck = cls.tmp / "deck.md"
        deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(6)),
            encoding="utf-8")
        cls.app = app.FlashdrillApp(
            state=app.AppState(stats_file=cls.tmp / "stats.json"),
            settings_file=cls.tmp / "settings.json")
        cls.app._load([deck])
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
        a._start_session("fade")
        self.pump(0.4)

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._adjust_open:
            a._toggle_adjust()
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        self.pump(0.3)

    def test_more_rows_mapped_tall_and_not_overlapping(self):
        a = self.app
        a._open_more()
        self.pump(0.4)
        self.assertIsNotNone(a._more_dialog)
        buttons = [btn for _key, btn in a._more_buttons]
        self.assertEqual(len(buttons), 16)
        self.assertEqual(
            [key for key, _btn in a._more_buttons],
            [label for label, _icon in MORE_ROWS])
        for btn in buttons:
            self.assertTrue(btn.winfo_ismapped(), btn._text)
            self.assertGreaterEqual(btn.winfo_height(), 40)
            self.assertEqual(btn.winfo_height(), 52)
            self.assertIsNotNone(btn._chip_color, btn._text)
        tops = [btn.winfo_rooty() for btn in buttons]
        for btn, top, next_top in zip(buttons, tops, tops[1:]):
            self.assertLessEqual(top + btn.winfo_height(), next_top)
        self.assertEqual(tops, sorted(tops))

    def test_more_scrolls_with_cancel_pinned(self):
        a = self.app
        a._open_more()
        self.pump(0.4)
        window = a._more_dialog
        canvas = a._more_canvas
        # Content is taller than the viewport: it must scroll.
        self.assertGreater(canvas.bbox("all")[3],
                           canvas.winfo_height())
        cancel_y = a._more_close_btn.winfo_rooty()
        self.assertTrue(a._more_close_btn.winfo_ismapped())
        canvas.yview_moveto(1.0)
        self.pump(0.3)
        # Cancel did not move; the last row scrolled into view.
        self.assertEqual(a._more_close_btn.winfo_rooty(), cancel_y)
        last = a._more_buttons[-1][1]
        self.assertLess(last.winfo_rooty() + last.winfo_height(),
                        window.winfo_rooty()
                        + window.winfo_height())
        self.assertGreaterEqual(last.winfo_rooty(),
                                window.winfo_rooty())

    def test_sheet_is_modal_and_esc_closes_top_only(self):
        a = self.app
        a._open_more()
        self.pump(0.4)
        self.assertIs(a.grab_current(), a._more_dialog)
        # A nested sheet takes the grab; Esc closes only it and
        # the grab returns to the More sheet underneath.
        a._confirm_sheet("確認", "內容", lambda: None)
        self.pump(0.3)
        self.assertEqual(len(a._sheet_stack), 2)
        top = a._sheet_stack[-1]
        self.assertIs(a.grab_current(), top)
        top.focus_force()
        self.pump(0.1)
        top.event_generate("<Escape>")
        self.pump(0.3)
        self.assertEqual(len(a._sheet_stack), 1)
        self.assertIsNotNone(a._more_dialog)
        self.assertIs(a.grab_current(), a._more_dialog)
        # Esc on More closes it and releases the grab entirely.
        first = a._more_buttons[0][1]
        first.focus_force()
        self.pump(0.1)
        first.event_generate("<Escape>")
        self.pump(0.3)
        self.assertIsNone(a._more_dialog)
        self.assertEqual(a._sheet_stack, [])
        self.assertIsNone(a.grab_current())

    def test_language_switch_syncs_open_more_sheet(self):
        a = self.app
        a._open_more()
        self.pump(0.4)
        window = a._more_dialog
        self.assertEqual(a._more_buttons[0][1]._text, "牌組")
        a._on_language(1)
        self.pump(0.4)
        # Same window, translated rows/groups/cancel/title.
        self.assertIs(a._more_dialog, window)
        self.assertEqual(a._more_buttons[0][1]._text, "Decks")
        self.assertEqual(a._more_buttons[5][1]._text,
                         "Open folder")
        self.assertEqual(a._more_close_btn._text, "Cancel")
        self.assertEqual(window.title(), "More")
        a._on_language(0)
        self.pump(0.4)
        self.assertIs(a._more_dialog, window)
        self.assertEqual(a._more_buttons[0][1]._text, "牌組")
        self.assertEqual(a._more_close_btn._text, "取消")

    def test_theme_switch_reopens_more_sheet(self):
        a = self.app
        a._open_more()
        self.pump(0.4)
        old_window = a._more_dialog
        a._toggle_theme()
        self.pump(0.6)
        self.assertEqual(a.theme, "night")
        self.assertIsNotNone(a._more_dialog)
        self.assertIsNot(a._more_dialog, old_window)
        self.assertEqual(len(a._more_buttons), 16)
        self.assertTrue(all(
            btn.winfo_ismapped() and btn.winfo_height() == 52
            for _key, btn in a._more_buttons))
        self.assertIs(a.grab_current(), a._more_dialog)
        a._toggle_theme()
        self.pump(0.6)
        self.assertEqual(a.theme, "light")
        self.assertIsNotNone(a._more_dialog)
        self.assertEqual(len(a._more_buttons), 16)

    def test_segmented_space_return_do_not_reveal(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        seg = a.seg_language
        seg.focus_force()
        self.pump(0.2)
        seg.event_generate("<space>")
        self.pump(0.2)
        self.assertFalse(a.session.revealed)
        self.assertEqual(seg.selected, 0)
        seg.event_generate("<Return>")
        self.pump(0.2)
        self.assertFalse(a.session.revealed)
        self.assertEqual(seg.selected, 0)
        # Left at the first segment stays (no wrap to English).
        seg.event_generate("<Left>")
        self.pump(0.2)
        self.assertEqual(seg.selected, 0)
        self.assertEqual(a.language, "zh")

    def test_segmented_mode_arrows_clamp(self):
        a = self.app
        a._toggle_adjust()
        self.pump(0.4)
        seg = a.seg_mode
        self.assertTrue(seg.winfo_ismapped())
        seg.select(0, animate=False, notify=False)
        seg.focus_force()
        self.pump(0.2)
        seg.event_generate("<Left>")
        seg.event_generate("<space>")
        self.pump(0.2)
        self.assertEqual(seg.selected, 0)
        self.assertFalse(a.session.revealed)
        seg.select(len(seg.options) - 1, animate=False,
                   notify=False)
        seg.event_generate("<Right>")
        self.pump(0.2)
        self.assertEqual(seg.selected, len(seg.options) - 1)
        self.assertFalse(a.session.revealed)
        seg.select(a._mode_index, animate=False, notify=False)
        a._toggle_adjust()
        self.pump(0.2)

    def test_text_width_cache_hits(self):
        a = self.app
        app._text_width.cache_clear()
        font = (app.FONT_CJK, 12)
        first = app._text_width(a, "顯示答案", font)
        second = app._text_width(a, "顯示答案", font)
        self.assertGreater(first, 0)
        self.assertEqual(first, second)
        info = app._text_width.cache_info()
        self.assertGreaterEqual(info.hits, 1)
        self.assertGreaterEqual(info.misses, 1)


if __name__ == "__main__":
    unittest.main()
