"""v3.8.0 desktop consistency audit (screenshot-verified).

Pure-white + night main screen / More sheet were captured under
Xvfb and inspected; the inconsistencies found are locked here:
the header arch motif no longer changes place after a narrow ->
wide resize and aligns with the control row, button labels use
the type-scale button token, the light card surface lifts above
the panel like the night one, the dashboard streak value stops
rendering CJK through the display serif, and the More sheet
Cancel edge aligns with the scrolled group cards.  Only the
Show-answer button reveals.

Headless logic tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import inspect
import os
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class TokenConsistencyTests(unittest.TestCase):
    def test_card_lifts_above_panel_in_both_themes(self):
        for name, tokens in app.THEMES.items():
            self.assertGreater(
                app.relative_luminance(tokens["card"]),
                app.relative_luminance(tokens["panel"]), name)
            self.assertGreaterEqual(
                app.contrast_ratio(tokens["fg"], tokens["card"]),
                10.0, name)
            self.assertGreaterEqual(
                app.contrast_ratio(tokens["muted"], tokens["card"]),
                4.5, name)
        light = app.THEMES["light"]
        # Still a whisper step off the pure-white field, and the
        # hairline still reads against the card.
        self.assertLess(app.relative_luminance(light["card"]),
                        app.relative_luminance(light["bg"]))
        self.assertLess(app.relative_luminance(light["hairline"]),
                        app.relative_luminance(light["card"]))

    def test_button_default_font_is_type_scale_token(self):
        default = inspect.signature(
            app.AnimatedButton.__init__).parameters["font_size"].default
        self.assertEqual(default, app.TYPE_SCALE["button"])
        # Segment labels deliberately stay micro (six mode slots).
        self.assertIn('TYPE_SCALE["micro"]', SRC)

    def test_one_scrollbar_thickness_token(self):
        self.assertEqual(app.SCROLLBAR_W, 8)
        self.assertNotIn("width=8,", SRC)
        self.assertGreaterEqual(SRC.count("width=SCROLLBAR_W"), 9)

    def test_more_sheet_geometry_tokens(self):
        self.assertIn('radius=RADIUS["menu"]', SRC)
        self.assertIn('concentric_radius(RADIUS["menu"], 6)', SRC)
        self.assertIn("padx=(0, SCROLLBAR_W)", SRC)
        self.assertEqual(
            app.concentric_radius(app.RADIUS["menu"], 6), 14)

    def test_dashboard_cjk_value_avoids_display_serif(self):
        self.assertIn("contains_cjk(value)", SRC)
        self.assertTrue(app.contains_cjk("0 天"))
        self.assertFalse(app.contains_cjk("0 days"))


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV380Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(8)),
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
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000+0+0")
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.6)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        a._flush_pending_saves()
        self.pump(0.2)

    def rel_x(self, widget):
        return widget.winfo_rootx() - self.app.winfo_rootx()

    def test_header_deco_place_and_alignment_stable(self):
        a = self.app
        deco, theme, lang = (a._header_deco, a.btn_theme,
                             a.seg_language)
        self.assertTrue(deco.winfo_ismapped())
        # Motif, then theme, then language — left to right.
        self.assertLess(self.rel_x(deco), self.rel_x(theme))
        self.assertLess(self.rel_x(theme), self.rel_x(lang))
        # Same height and top edge as the control row.
        self.assertEqual(deco.winfo_height(), theme.winfo_height())
        self.assertEqual(deco.winfo_rooty(), theme.winfo_rooty())
        wide_x = self.rel_x(deco)
        # Narrow hides it; returning wide restores the same place
        # (it used to land between theme and language).
        a.geometry("760x720+0+0")
        self.pump(0.6)
        self.assertFalse(deco.winfo_ismapped())
        a.geometry("1040x1000+0+0")
        self.pump(0.6)
        self.assertTrue(deco.winfo_ismapped())
        self.assertEqual(self.rel_x(deco), wide_x)
        self.assertLess(self.rel_x(deco), self.rel_x(theme))

    def test_main_controls_share_button_type_size(self):
        a = self.app
        for btn in (a.btn_theme, a.btn_new_card, a.btn_more):
            self.assertEqual(btn._font[1], app.TYPE_SCALE["button"],
                             btn._text)
        # Reveal stays the one larger primary label.
        self.assertGreater(a.btn_reveal._font[1],
                           app.TYPE_SCALE["button"])

    def test_dashboard_streak_value_uses_cjk_face(self):
        a = self.app
        a._draw_dashboard_now()
        self.pump(0.2)
        canvas = a.dashboard
        families = {}
        for item in canvas.find_all():
            if canvas.type(item) != "text":
                continue
            text = canvas.itemcget(item, "text")
            font_name = canvas.itemcget(item, "font")
            try:
                family = a.tk.call("font", "actual", font_name,
                                   "-family")
            except Exception:
                family = str(font_name)
            families[text] = family
        streak = [t for t in families if t.endswith("天")]
        self.assertTrue(streak, families)
        self.assertNotIn("Playfair", families[streak[0]])
        self.assertTrue(
            "huninn" in families[streak[0]]
            or "粉圓" in families[streak[0]]
            or families[streak[0]] == app.FONT_CJK,
            families[streak[0]])

    def test_more_sheet_edges_and_type_align(self):
        a = self.app
        a._open_more()
        self.pump(0.8)
        dialog = a._more_dialog
        self.assertIsNotNone(dialog)
        rows = [btn for _key, btn in a._more_buttons]
        self.assertTrue(rows)
        # Every row: same height, concentric radius, button type.
        for btn in rows:
            self.assertEqual(btn.winfo_height(), a.MORE_ROW_H)
            self.assertEqual(
                btn._radius,
                app.concentric_radius(app.RADIUS["menu"], 6))
            self.assertEqual(btn._font[1], app.TYPE_SCALE["button"])
            self.assertEqual(btn.fill, app.COLORS["card"])
        close = a._more_close_btn
        self.assertEqual(close._font[1], app.TYPE_SCALE["button"])
        # Cancel left edge aligns with the group card (row - inset)
        # and its right edge ends on the card edge, reserving the
        # scrollbar gutter instead of protruding past the cards.
        row = rows[0]
        self.assertEqual(close.winfo_rootx(), row.winfo_rootx() - 6)
        self.assertEqual(
            close.winfo_rootx() + close.winfo_width(),
            row.winfo_rootx() + row.winfo_width() + 6)
        self.assertEqual(close.winfo_width(),
                         row.winfo_width() + 12)

    def test_light_and_night_geometry_match(self):
        a = self.app
        light = (a.btn_theme.winfo_width(),
                 a.seg_language.winfo_width(),
                 a.btn_more.winfo_width(),
                 a.btn_reveal.winfo_height())
        a._toggle_theme()
        self.pump(0.8)
        self.assertEqual(a.theme, "night")
        night = (a.btn_theme.winfo_width(),
                 a.seg_language.winfo_width(),
                 a.btn_more.winfo_width(),
                 a.btn_reveal.winfo_height())
        self.assertEqual(light, night)
        # Answer still hidden after the theme flip: only the
        # Show-answer button reveals.
        self.assertFalse(getattr(a, "revealed", False))


if __name__ == "__main__":
    unittest.main()
