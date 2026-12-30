"""v3.1.0 themes: pure-white light + night, tokens & persistence.

Headless: token contracts for both themes, apply_theme mutating the
live COLORS dict in place, settings round-trip for the persisted
choice, sun/moon icons registered, and the mobile CSS/JS carrying
the same two palettes with a localStorage-backed toggle.
"""

import tempfile
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


def luminance(hex_color: str) -> float:
    def linear(channel: int) -> float:
        value = channel / 255.0
        return (value / 12.92 if value <= 0.03928
                else ((value + 0.055) / 1.055) ** 2.4)

    r, g, b = app.parse_color(hex_color)
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


def contrast(first: str, second: str) -> float:
    light, dark = sorted((luminance(first), luminance(second)),
                         reverse=True)
    return (light + 0.05) / (dark + 0.05)


class TestThemeTokens(unittest.TestCase):
    def tearDown(self):
        app.apply_theme("light")

    def test_both_themes_share_the_same_token_set(self):
        self.assertEqual(len(app.THEMES), 24)
        self.assertIn("sakura", app.THEMES)
        self.assertEqual(set(app.THEMES["light"]),
                         set(app.THEMES["night"]))

    def test_light_background_is_pure_white(self):
        light = app.THEMES["light"]
        self.assertEqual(light["bg"], "#ffffff")
        # Whisper-grey surfaces + hairline keep layers on white.
        self.assertLess(luminance(light["card"]), luminance(light["bg"]))
        self.assertLess(luminance(light["hairline"]),
                        luminance(light["card"]))
        self.assertEqual(light["accent"], "#111111")
        self.assertEqual(light["accent_fg"], "#ffffff")

    def test_night_theme_inverts_the_pill(self):
        night = app.THEMES["night"]
        self.assertLess(luminance(night["bg"]), 0.01)
        self.assertGreater(luminance(night["card"]),
                           luminance(night["bg"]))
        self.assertGreater(luminance(night["fg"]), 0.85)
        # White pill, black text.
        self.assertGreater(luminance(night["accent"]), 0.85)
        self.assertLess(luminance(night["accent_fg"]), 0.02)

    def test_contrast_readable_in_both_themes(self):
        for name, tokens in app.THEMES.items():
            self.assertGreaterEqual(
                contrast(tokens["fg"], tokens["card"]), 10.0 if name in ("light","night") else 4.5, name)
            self.assertGreaterEqual(
                contrast(tokens["fg"], tokens["bg"]), 10.0 if name in ("light","night") else 4.5, name)
            self.assertGreaterEqual(
                contrast(tokens["muted"], tokens["card"]), 4.5, name)
            self.assertGreaterEqual(
                contrast(tokens["accent_fg"], tokens["accent"]),
                10.0 if name in ("light", "night") else 4.5, name)
            for semantic in ("green", "red", "orange", "teal"):
                self.assertGreaterEqual(
                    contrast(tokens[semantic], tokens["card"]),
                    2.5, f"{name} {semantic}")

    def test_apply_theme_mutates_live_colors_in_place(self):
        live = app.COLORS
        self.assertEqual(app.apply_theme("night"), "night")
        self.assertIs(app.COLORS, live)
        self.assertEqual(app.COLORS["bg"], "#0b0b0f")
        self.assertEqual(app.CURRENT_THEME, "night")
        self.assertEqual(app.apply_theme("light"), "light")
        self.assertEqual(app.COLORS["bg"], "#ffffff")

    def test_unknown_theme_falls_back_to_light(self):
        for bad in (None, "", "sepia", 42):
            self.assertEqual(app.normalize_theme(bad), "light")
            self.assertEqual(app.apply_theme(bad), "light")

    def test_sun_moon_icons_registered(self):
        for glyph in ("sun", "moon"):
            self.assertIn(glyph, app.ICONS)
        self.assertEqual(app.CONTROL_ICONS["theme_light"], "sun")
        self.assertEqual(app.CONTROL_ICONS["theme_night"], "moon")

    def test_theme_strings_bilingual(self):
        for language in ("zh", "en"):
            for key in ("theme", "theme_light", "theme_night"):
                self.assertIn(key, app.STRINGS[language])


class TestThemePersistence(unittest.TestCase):
    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            app.save_settings({"theme": "night", "language": "zh"}, path)
            loaded = app.load_settings(path)
            self.assertEqual(loaded["theme"], "night")
            self.assertEqual(app.normalize_theme(loaded["theme"]),
                             "night")

    def test_missing_theme_defaults_light(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = app.load_settings(Path(tmp) / "nope.json")
            self.assertEqual(
                app.normalize_theme(loaded.get("theme", "light")),
                "light")


class TestMobileTheme(unittest.TestCase):
    def test_mobile_css_has_both_palettes(self):
        css = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")
        self.assertIn("--bg:#ffffff", css)
        self.assertIn('[data-theme="night"]', css)
        self.assertIn("--bg:#0b0b0f", css)
        self.assertNotIn("#c9d2d0", css)

    def test_mobile_toggle_persists_in_localstorage_state(self):
        js = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
        self.assertIn('theme: "light"', js)
        self.assertIn("dataset.theme", js)
        self.assertIn('$("theme").addEventListener', js)
        html = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="theme"', html)


if __name__ == "__main__":
    unittest.main()
