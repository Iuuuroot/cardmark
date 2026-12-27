"""v3.8.6 desktop finale: visual consistency sweep, bilingual
copy completeness, final bug scan.

Locked here: solid fills (night pastel green/red, deck-cover
colours) take a contrast-chosen ink/white foreground instead of
hard-coded white (2.0-2.4:1 before), light-theme tertiary text
clears 4.5:1 on every surface, both themes keep identical token
sets with pure-white light bg, zh/en copy is in full parity
(keys, placeholders, dynamic key families), no native menus, and
the cover-sheet swatches share the pill radius of the same-size
deck-row cover button.  Only the Show-answer button reveals.

Headless tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class OnSolidColorTests(unittest.TestCase):
    def test_deep_fills_keep_white_pastel_take_ink(self):
        on = app.on_solid_color
        # Light-theme semantic fills are deep: white stays.
        self.assertEqual(on(app.THEMES["light"]["green"]), "#ffffff")
        self.assertEqual(on(app.THEMES["light"]["red"]), "#ffffff")
        # Night green/red are pastel: white was 2.2:1, ink ~8:1.
        self.assertEqual(on(app.THEMES["night"]["green"]), "#111111")
        self.assertEqual(on(app.THEMES["night"]["red"]), "#111111")
        # Bright cover colours take ink; ink cover keeps white.
        self.assertEqual(on("#F5A623"), "#111111")   # amber
        self.assertEqual(on("#1C1C1E"), "#ffffff")   # ink

    def test_every_solid_fill_clears_4_5(self):
        semantic = [t[k] for t in app.THEMES.values()
                    for k in ("green", "red", "accent")]
        for fill in semantic:
            self.assertGreaterEqual(
                app.contrast_ratio(app.on_solid_color(fill), fill),
                4.5, fill)
        # Cover colours: always the better of ink/white (violet's
        # ceiling is 4.46:1; every other cover clears 4.5).
        for _name, fill in flashdrill.DECK_COVER_COLORS:
            best = max(app.contrast_ratio("#111111", fill),
                       app.contrast_ratio("#ffffff", fill))
            self.assertAlmostEqual(
                app.contrast_ratio(app.on_solid_color(fill), fill),
                best, places=6, msg=fill)
            self.assertGreaterEqual(best, 4.4, fill)

    def test_no_hard_coded_white_foreground_left(self):
        self.assertNotIn('fg="#ffffff"', SRC)
        self.assertNotIn('icon_color="#ffffff"', SRC)
        self.assertNotIn(', "#ffffff")', SRC.replace(
            'contrast_ratio("#ffffff", fill)', ""))


class ThemeConsistencyTests(unittest.TestCase):
    def test_token_parity_and_pure_white(self):
        light, night = app.THEMES["light"], app.THEMES["night"]
        self.assertEqual(set(light), set(night))
        self.assertEqual(light["bg"], "#ffffff")  # 純白
        self.assertLess(app.relative_luminance(night["bg"]), 0.02)

    def test_text_contrast_floors_both_themes(self):
        for name, theme in app.THEMES.items():
            for fg, floor in (("fg", 12.0), ("muted", 4.5),
                              ("faint", 4.5)):
                for bg in ("bg", "panel", "card"):
                    self.assertGreaterEqual(
                        app.contrast_ratio(theme[fg], theme[bg]),
                        floor, f"{name} {fg} on {bg}")

    def test_design_token_ladders(self):
        self.assertGreater(app.RADIUS["card"], app.RADIUS["panel"])
        self.assertGreater(app.RADIUS["panel"], app.RADIUS["menu"])
        self.assertGreater(app.RADIUS["menu"],
                           app.RADIUS["control"])
        self.assertGreater(app.RADIUS["control"],
                           app.RADIUS["input"])
        spaces = [app.SPACE[k] for k in
                  ("page", "section", "group", "item", "tight")]
        self.assertEqual(spaces, sorted(spaces, reverse=True))
        self.assertIn("粉圓", " ".join(app.FONT_CJK_STACK))
        # Cover swatches converged on the pill radius.
        self.assertNotIn("radius=14", SRC)


class BilingualCopyTests(unittest.TestCase):
    def test_key_and_placeholder_parity(self):
        zh, en = app.STRINGS["zh"], app.STRINGS["en"]
        self.assertEqual(set(zh), set(en))
        for key in zh:
            self.assertEqual(
                sorted(re.findall(r"\{(\w+)", zh[key])),
                sorted(re.findall(r"\{(\w+)", en[key])), key)
            if key != "plan_status_none":  # intentionally blank
                self.assertTrue(zh[key].strip(), key)
                self.assertTrue(en[key].strip(), key)

    def test_dynamic_key_families_complete(self):
        zh, en = app.STRINGS["zh"], app.STRINGS["en"]
        families = (
            [f"theme_{t}" for t in app.THEME_NAMES]
            + [f"test_kind_{k}" for k in flashdrill.TEST_KINDS]
            + [f"test_chip_{k}" for k in flashdrill.TEST_KINDS]
            + [f"mode_{m}" for m in
               ("all", "due", "missed", "favorites", "leeches",
                "mistakes")]
            + [f"plan_status_{s}" for s in
               ("ahead", "on_track", "behind", "done", "past",
                "none")]
            + [f"sort_{s}" for s in
               ("due", "accuracy", "added", "question")])
        for key in families:
            self.assertIn(key, zh)
            self.assertIn(key, en)

    def test_no_untranslated_or_stray_punctuation(self):
        zh, en = app.STRINGS["zh"], app.STRINGS["en"]
        for key, value in en.items():
            self.assertIsNone(
                re.search(r"[，。！？：「」『』、]", value), key)
        for key, value in zh.items():
            # Proper nouns / format-only strings may match.
            if len(value) > 3 and value == en[key] and \
                    key not in ("export_anki", "test_kind_line",
                                "badge_progress", "plan_ring"):
                self.fail(f"identical zh/en copy: {key}={value!r}")

    def test_no_native_menus_or_dialogs(self):
        self.assertNotIn("tk.Menu", SRC)
        self.assertNotIn("messagebox", SRC)
        self.assertNotIn("simpledialog", SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV386Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "## 蘋果 apple\n一種水果\n\n## 香蕉 banana\n黃色水果\n",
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

    def test_more_and_reveal_buttons_present_both_themes(self):
        a = self.app
        self.assertEqual(a.theme, "light")
        for theme in ("night", "light"):
            a._toggle_theme()  # rebuilds tree in the new theme
            self.pump(0.5)
            self.assertEqual(a.theme, theme)
            self.assertTrue(a.btn_more.winfo_ismapped())
            self.assertTrue(a.btn_reveal.winfo_ismapped())
            self.assertEqual(a.cget("bg"),
                             app.THEMES[theme]["bg"])

    def test_only_show_answer_button_reveals(self):
        a = self.app
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.5)
        self.assertFalse(a.session.revealed)
        # Clicking the card itself must not reveal (nor shake).
        a.txt_card.event_generate("<Button-1>", x=60, y=60)
        self.pump(0.3)
        self.assertFalse(a.session.revealed)
        a._reveal()
        self.assertTrue(a.session.revealed)


if __name__ == "__main__":
    unittest.main()
