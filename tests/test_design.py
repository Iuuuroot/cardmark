"""Headless tests for the v2.6.0 cool-mist light design tokens.

The design contract: a cool blue-grey mist field (de-yellowed —
the blue channel sits at or above red, so it never reads
yellow-green),
content floating on white cards, a white / light-grey / grey / black
palette with black as the single accent, desaturated semantics,
concentric corner radii, readable contrast, and a bundled-first
editorial font stack (Playfair Display + Inter, system fallback).  These tests keep future edits honest.
"""

import colorsys
import unittest

import flashdrill_app as app


def saturation(hex_color: str) -> float:
    r, g, b = (c / 255.0 for c in app.parse_color(hex_color))
    return colorsys.rgb_to_hsv(r, g, b)[1]


def chroma(hex_color: str) -> float:
    """Absolute channel spread — how much colour is actually present."""
    channels = app.parse_color(hex_color)
    return (max(channels) - min(channels)) / 255.0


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


class TestPaletteRestraint(unittest.TestCase):
    SURFACES = ("panel", "card", "badge", "track", "hairline", "pill",
                "pill_fg", "fg", "muted", "faint")
    SEMANTICS = ("green", "red", "orange", "teal")

    def test_cool_mist_field_and_white_cards(self):
        bg = app.COLORS["bg"]
        self.assertEqual(bg, "#c9d2d0")
        self.assertGreater(luminance(bg), 0.45)
        self.assertLess(saturation(bg), 0.20)
        r, g, b = app.parse_color(bg)
        self.assertGreater(g, r)
        self.assertGreaterEqual(g, b)
        for name in ("panel", "card", "pill"):
            self.assertGreater(luminance(app.COLORS[name]), 0.85, name)
            self.assertGreater(luminance(app.COLORS[name]),
                               luminance(bg), name)

    def test_background_is_not_yellow(self):
        # Yellow-green reads as R close to G with B trailing.  The
        # cool mist keeps blue at/above red and the hue in the
        # blue-grey-green sector, for every field-adjacent token.
        for name in ("bg", "void", "shadow", "track", "hairline",
                     "badge"):
            r, g, b = app.parse_color(app.COLORS[name])
            self.assertGreaterEqual(b, r, f"{name} reads yellow")
            hue = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0]
            self.assertGreaterEqual(hue, 0.38, f"{name} hue too warm")
            self.assertLessEqual(hue, 0.58, f"{name} hue too blue")

    def test_surfaces_are_neutral(self):
        for name in self.SURFACES:
            self.assertLess(chroma(app.COLORS[name]), 0.06,
                            f"{name} should stay neutral")

    def test_black_is_the_single_accent(self):
        self.assertEqual(app.COLORS["accent"], "#111111")
        saturated = [name for name, value in app.COLORS.items()
                     if saturation(value) > 0.55]
        self.assertEqual(saturated, [])

    def test_semantics_are_desaturated(self):
        for name in self.SEMANTICS:
            sat = saturation(app.COLORS[name])
            self.assertLess(sat, 0.55, f"{name} too saturated")
            self.assertGreater(sat, 0.10, f"{name} lost its meaning")

    def test_light_ladder_and_text_hierarchy(self):
        self.assertLess(luminance(app.COLORS["bg"]),
                        luminance(app.COLORS["track"]))
        self.assertLess(luminance(app.COLORS["track"]),
                        luminance(app.COLORS["badge"]))
        self.assertLess(luminance(app.COLORS["badge"]),
                        luminance(app.COLORS["card"]))
        self.assertLess(luminance(app.COLORS["fg"]),
                        luminance(app.COLORS["muted"]))
        self.assertLess(luminance(app.COLORS["muted"]),
                        luminance(app.COLORS["faint"]))

    def test_contrast_is_readable(self):
        self.assertGreaterEqual(
            contrast(app.COLORS["fg"], app.COLORS["card"]), 12.0)
        self.assertGreaterEqual(
            contrast(app.COLORS["muted"], app.COLORS["card"]), 4.5)
        self.assertGreaterEqual(
            contrast(app.COLORS["fg"], app.COLORS["bg"]), 7.0)
        self.assertGreaterEqual(
            contrast(app.COLORS["muted"], app.COLORS["bg"]), 4.0)
        self.assertGreaterEqual(
            contrast("#ffffff", app.COLORS["accent"]), 12.0)
        self.assertGreaterEqual(
            contrast(app.COLORS["pill_fg"], app.COLORS["pill"]), 12.0)


class TestGeometryTokens(unittest.TestCase):
    def test_concentric_radius(self):
        self.assertEqual(app.concentric_radius(28, 14), 14)
        self.assertEqual(app.concentric_radius(14, 3), 11)
        self.assertEqual(app.concentric_radius(10, 20), 0)

    def test_radius_ladder(self):
        self.assertGreater(app.RADIUS["card"], app.RADIUS["panel"])
        self.assertGreater(app.RADIUS["panel"], app.RADIUS["control"])
        self.assertEqual(
            app.concentric_radius(app.RADIUS["control"], 3), 15)

    def test_apple_round_radii(self):
        # v2.9.1: edges stepped up across the board — card, panel,
        # sheet, menu, control and input all clear Apple-round floors.
        floors = {"card": 34, "panel": 26, "sheet": 28, "menu": 20,
                  "control": 18, "input": 16}
        for name, floor in floors.items():
            self.assertGreaterEqual(app.RADIUS[name], floor, name)
        self.assertGreater(app.RADIUS["card"], app.RADIUS["sheet"])
        self.assertGreater(app.RADIUS["sheet"], app.RADIUS["panel"])
        self.assertGreater(app.RADIUS["menu"], app.RADIUS["control"])

    def test_menu_hover_radius_is_concentric(self):
        self.assertEqual(app.menu_row_radius(),
                         app.concentric_radius(app.RADIUS["menu"],
                                               app.MENU_PAD))
        self.assertEqual(app.menu_row_radius(), 12)
        self.assertGreaterEqual(app.MENU_ROW_H, 44)  # touch target
        self.assertGreaterEqual(app.MENU_PAD, 8)

    def test_spacing_breathes(self):
        self.assertGreaterEqual(app.SPACE["page"], 36)
        scale = [app.SPACE[k] for k in
                 ("page", "section", "group", "item", "tight")]
        self.assertEqual(scale, sorted(scale, reverse=True))


class TestFontStack(unittest.TestCase):
    def test_prefers_bundled_then_system_sans(self):
        self.assertEqual(
            app.choose_font_family(app.FONT_STACK,
                                   {"Inter", "Segoe UI", "DejaVu Sans"}),
            "Inter")
        self.assertEqual(
            app.choose_font_family(app.FONT_STACK,
                                   {"Segoe UI", "DejaVu Sans"}),
            "Segoe UI")
        self.assertEqual(
            app.choose_font_family(app.FONT_CJK_STACK,
                                   {"Microsoft JhengHei UI"}),
            "Microsoft JhengHei UI")
        self.assertEqual(
            app.choose_font_family(app.FONT_DISPLAY_STACK,
                                   {"Playfair Display SemiBold",
                                    "Georgia"}),
            "Playfair Display SemiBold")

    def test_fallback_when_nothing_installed(self):
        self.assertEqual(app.choose_font_family(app.FONT_STACK, set()),
                         app.FONT_STACK[-1])
        self.assertEqual(
            app.choose_font_family(app.FONT_NUM_STACK, {"Consolas"}),
            "Consolas")


if __name__ == "__main__":
    unittest.main()
