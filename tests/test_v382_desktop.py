"""v3.8.2 desktop polish: long-card typography, keyboard flow
parity, and smooth window resize.

Locked here: card type steps down with content length (CJK
counts double-width) and back up for short cards, the hint
label scrolls into view behind a long question, PageDown /
Down / Home / End scroll the long card (and the open adjust
overlay) without leaking into typing fields or sheets, the
keypad grades/picks/reveals like the main keyboard, a resize
burst coalesces into one frame layout, a window move does
not relayout, an unchanged frame skips the shadow repaint,
and the reading position survives a resize rewrap.  Only
the Show-answer button (or Space) reveals.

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


class CardTypeTests(unittest.TestCase):
    def test_content_units(self):
        self.assertEqual(app.card_content_units(""), 0)
        self.assertEqual(app.card_content_units("hello"), 5)
        # Wide glyphs count double; a newline costs a line.
        self.assertEqual(app.card_content_units("中文問題"), 8)
        self.assertGreater(app.card_content_units("a\nb"),
                           app.card_content_units("ab"))

    def test_short_cards_keep_display_size(self):
        self.assertEqual(
            app.card_type_sizes(20, 20),
            (app.TYPE_SCALE["card_question"],
             app.TYPE_SCALE["card_answer"]))

    def test_long_content_steps_down_monotonically(self):
        sizes = [app.card_type_sizes(units, units)
                 for units in (0, 200, 400, 800, 2000, 9000)]
        questions = [q for q, _a in sizes]
        answers = [a for _q, a in sizes]
        self.assertEqual(questions, sorted(questions,
                                           reverse=True))
        self.assertEqual(answers, sorted(answers, reverse=True))
        # Floors stay readable, never microscopic.
        self.assertGreaterEqual(questions[-1], 17)
        self.assertGreaterEqual(answers[-1], 14)
        self.assertLess(questions[-1], questions[0])
        self.assertLess(answers[-1], answers[0])


class KeyboardMappingTests(unittest.TestCase):
    def test_keypad_resolves_like_main_keyboard(self):
        for digit in "1234":
            self.assertEqual(
                app.normalize_shortcut_key(f"KP_{digit}", ""),
                digit)
        self.assertEqual(
            app.normalize_shortcut_key("KP_Space", ""), " ")
        self.assertEqual(
            app.normalize_shortcut_key("KP_Divide", ""), "/")
        self.assertEqual(
            app.normalize_shortcut_key("KP_Multiply", ""), "*")
        self.assertEqual(
            app.normalize_shortcut_key("KP_Enter", ""), "Return")

    def test_chars_and_named_keys_pass_through(self):
        self.assertEqual(
            app.normalize_shortcut_key("question", "?"), "?")
        self.assertEqual(
            app.normalize_shortcut_key("Right", ""), "Right")
        self.assertEqual(
            app.normalize_shortcut_key("Escape", "\x1b"),
            "Escape")
        self.assertEqual(app.normalize_shortcut_key("", ""), "")

    def test_scroll_keys(self):
        self.assertEqual(app.card_scroll_delta("Next"),
                         ("pages", 1))
        self.assertEqual(app.card_scroll_delta("Prior"),
                         ("pages", -1))
        self.assertEqual(app.card_scroll_delta("KP_Next"),
                         ("pages", 1))
        self.assertEqual(app.card_scroll_delta("End")[0], "end")
        self.assertEqual(app.card_scroll_delta("Home")[0], "end")
        self.assertLess(app.card_scroll_delta("Down")[1],
                        3)  # arrows nudge, pages jump
        self.assertIsNone(app.card_scroll_delta("Left"))
        self.assertIsNone(app.card_scroll_delta("a"))
        self.assertIsNone(app.card_scroll_delta(""))

    def test_resize_and_hint_wiring(self):
        self.assertIn("_schedule_resize_layout", SRC)
        self.assertIn("RESIZE_FRAME_MS", SRC)
        self.assertIn(r'"\0mark:hint_label"', SRC)
        self.assertNotIn("yview_moveto(0.24)", SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV382Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(16)),
            encoding="utf-8")
        cls.long_deck = cls.tmp / "long.md"
        long_q = " ".join(["photosynthesis"] * 60)
        long_a = " ".join(
            ["mitochondria powerhouse explanation"] * 40)
        long_cjk = "這是一個很長的中文問題用來測試排版" * 14
        cls.long_deck.write_text(
            f"## {long_q}\n{long_a}\n\n"
            f"## {long_cjk}\n{long_cjk}\n",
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
        a.geometry("1040x1000+0+0")
        a._mode_index = 0
        a.seg_mode.select(0, animate=False)
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.6)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._adjust_open:
            a._toggle_adjust()
        a._flush_pending_saves()
        self.pump(0.2)

    def load_long(self):
        a = self.app
        a._load([self.long_deck])
        a._start_session("fade")
        self.pump(0.8)
        return a

    def fake_key(self, keysym, widget=None, char=""):
        return types.SimpleNamespace(
            widget=widget if widget is not None else self.app,
            keysym=keysym, char=char, state=0)

    # -- long-card typography -----------------------------------
    def test_long_card_type_steps_down_and_back(self):
        a = self.load_long()
        self.assertLess(a._card_qsize,
                        app.TYPE_SCALE["card_question"])
        self.assertEqual(a._card_padx, 26)
        font = str(a.txt_card.cget("font"))
        self.assertTrue(font.endswith(str(a._card_qsize)), font)
        # Reveal (button twin) steps the answer down too.
        a._reveal()
        self.pump(0.8)
        self.assertTrue(a.session.revealed)
        self.assertLess(a._card_asize,
                        app.TYPE_SCALE["card_answer"])
        # A short card restores the display sizes + padding.
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.8)
        self.assertEqual(a._card_qsize,
                         app.TYPE_SCALE["card_question"])
        self.assertEqual(a._card_asize,
                         app.TYPE_SCALE["card_answer"])
        self.assertEqual(a._card_padx, 38)

    def test_hint_scrolls_into_view_behind_long_question(self):
        a = self.load_long()
        a._show_hint()
        self.pump(1.0)
        self.assertTrue(a.session.hint_shown)
        self.assertFalse(a.session.revealed)
        box = a.txt_card.bbox("end-2c")
        self.assertIsNotNone(box)  # hint tail is on screen
        self.assertLessEqual(box[1] + box[3],
                             a.txt_card.winfo_height() + 2)

    # -- keyboard flow ------------------------------------------
    def test_keyboard_scrolls_long_card(self):
        a = self.load_long()
        a.focus_force()
        self.pump(0.2)
        self.assertEqual(a.txt_card.yview()[0], 0.0)
        a.event_generate("<Down>", when="now")
        self.pump(0.2)
        down_top = a.txt_card.yview()[0]
        self.assertGreater(down_top, 0.0)
        a.event_generate("<Home>", when="now")
        self.pump(0.2)
        self.assertEqual(a.txt_card.yview()[0], 0.0)
        a.event_generate("<Next>", when="now")
        self.pump(0.2)
        page_top = a.txt_card.yview()[0]
        self.assertGreater(page_top, down_top)
        a.event_generate("<End>", when="now")
        self.pump(0.2)
        self.assertEqual(a.txt_card.yview()[1], 1.0)
        a.event_generate("<Prior>", when="now")
        self.pump(0.2)
        self.assertLess(a.txt_card.yview()[0], 1.0)
        # Scrolling never reveals: only Show-answer does.
        self.assertFalse(a.session.revealed)

    def test_scroll_keys_pause_while_typing_and_in_sheets(self):
        a = self.load_long()
        top = a.txt_card.yview()[0]
        entry = a.ent_typed.entry
        result = a._on_shortcut_key(
            self.fake_key("Next", widget=entry))
        self.assertIsNone(result)
        self.assertEqual(a.txt_card.yview()[0], top)
        a._open_shortcuts()
        self.pump(0.6)
        result = a._on_shortcut_key(self.fake_key(
            "Next", widget=a._shortcuts_dialog))
        self.assertIsNone(result)
        self.assertEqual(a.txt_card.yview()[0], top)
        a._close_top_sheet()
        self.pump(0.3)

    def test_keypad_reveals_and_grades(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        a._on_shortcut_key(self.fake_key("KP_Space"))
        self.pump(0.8)
        self.assertTrue(a.session.revealed)
        index = a.session.index
        a._on_shortcut_key(self.fake_key("KP_3"))
        self.pump(0.8)
        self.assertEqual(a.session.index, index + 1)
        self.assertFalse(a.session.revealed)

    def test_keypad_picks_multiple_choice_option(self):
        a = self.app
        a._toggle_multiple_choice()
        self.pump(0.8)
        self.assertIsNotNone(a._mc_current)
        a._on_shortcut_key(self.fake_key("KP_2"))
        self.pump(0.4)
        self.assertTrue(a._mc_answered)
        a._toggle_multiple_choice()
        self.pump(0.5)

    def test_adjust_overlay_scrolls_from_keyboard(self):
        a = self.app
        a.geometry("760x720+0+0")
        self.pump(0.6)
        a._toggle_adjust()
        self.pump(0.6)
        first, last = a._adjust_canvas.yview()
        if last - first >= 0.999:
            self.skipTest("adjust content fits this window")
        card_top = a.txt_card.yview()[0]
        a.focus_force()
        a.event_generate("<Next>", when="now")
        self.pump(0.3)
        self.assertGreater(a._adjust_canvas.yview()[0], first)
        self.assertEqual(a.txt_card.yview()[0], card_top)
        a._toggle_adjust()
        self.pump(0.3)

    # -- resize --------------------------------------------------
    def test_resize_burst_coalesces_to_one_frame(self):
        a = self.app
        self.pump(0.4)  # drain any pending settle
        calls = []
        original = a._layout_card
        a._layout_card = lambda: (calls.append(1), original())[1]
        try:
            for step in range(30):
                a._on_card_resize(None)
                a._on_window_resize(types.SimpleNamespace(
                    widget=a, width=1040 - step,
                    height=1000 - step))
            # Nothing repainted synchronously per event...
            self.assertEqual(calls, [])
            self.pump(0.5)
            # ...and the burst settles in at most a frame or
            # two (relayout may queue one trailing settle).
            self.assertGreaterEqual(len(calls), 1)
            self.assertLessEqual(len(calls), 2)
        finally:
            a._layout_card = original
            a.geometry("1040x1000+0+0")
            self.pump(0.5)

    def test_window_move_does_not_relayout(self):
        a = self.app
        self.pump(0.4)
        size = a._window_size
        self.assertIsNotNone(size)
        a._on_window_resize(types.SimpleNamespace(
            widget=a, width=size[0], height=size[1]))
        self.assertIsNone(a._resize_after)

    def test_unchanged_frame_skips_shadow_repaint(self):
        a = self.app
        self.pump(0.4)
        a._layout_card()
        items = a.card_bg.find_all()
        a._layout_card()
        self.assertEqual(a.card_bg.find_all(), items)
        a._set_card_dx(6.0)
        self.assertNotEqual(a.card_bg.find_all(), items)
        a._set_card_dx(0.0)
        self.pump(0.2)

    def test_resize_keeps_reading_position_and_final_size(self):
        a = self.load_long()
        a.txt_card.yview_moveto(0.5)
        self.pump(0.2)
        self.assertGreater(a.txt_card.yview()[0], 0.2)
        a.geometry("760x820+0+0")
        self.pump(0.9)
        self.assertGreater(a.txt_card.yview()[0], 0.15)
        self.assertEqual(a.winfo_width(), 760)
        self.assertLessEqual(
            a.txt_card.winfo_width(),
            a.card_outer.winfo_width())
        a.geometry("1040x1000+0+0")
        self.pump(0.9)
        self.assertTrue(a.dashboard.winfo_ismapped())


if __name__ == "__main__":
    unittest.main()
