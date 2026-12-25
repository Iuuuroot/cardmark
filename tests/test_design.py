"""Headless tests for the v2.3.0 Apple-restraint design tokens.

The design contract: surfaces are neutral obsidian/graphite, exactly
one saturated accent exists, semantic colours are desaturated and
small, corner radii stay concentric, and the font stack prefers the
system sans.  These tests keep future edits honest.
"""

import colorsys
import unittest

import flashdrill_app as app


def saturation(hex_color: str) -> float:
    """HSV saturation; near-black neutrals read high, so surfaces are
    judged by absolute chroma instead (see ``chroma``)."""
    r, g, b = (c / 255.0 for c in app.parse_color(hex_color))
    return colorsys.rgb_to_hsv(r, g, b)[1]


def chroma(hex_color: str) -> float:
    """Absolute channel spread — how much colour is actually present."""
    channels = app.parse_color(hex_color)
    return (max(channels) - min(channels)) / 255.0


class TestPaletteRestraint(unittest.TestCase):
    SURFACES = ("bg", "panel", "card", "track", "hairline", "pill",
                "pill_fg", "fg", "muted", "faint", "shadow")
    SEMANTICS = ("green", "red", "orange", "teal")

    def test_surfaces_are_neutral(self):
        for name in self.SURFACES:
            self.assertLess(chroma(app.COLORS[name]), 0.05,
                            f"{name} should stay neutral")

    def test_exactly_one_saturated_accent(self):
        saturated = [name for name, value in app.COLORS.items()
                     if saturation(value) > 0.55]
        self.assertEqual(saturated, ["accent"])
        self.assertEqual(app.COLORS["accent"], "#0a84ff")

    def test_semantics_are_desaturated(self):
        for name in self.SEMANTICS:
            sat = saturation(app.COLORS[name])
            self.assertLess(sat, 0.55, f"{name} too saturated")
            self.assertGreater(sat, 0.10, f"{name} lost its meaning")

    def test_obsidian_to_graphite_ladder(self):
        def lum(name):
            r, g, b = app.parse_color(app.COLORS[name])
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        self.assertLess(lum("bg"), lum("panel"))
        self.assertLess(lum("panel"), lum("card"))
        self.assertLess(lum("card"), lum("track"))
        self.assertLess(lum("track"), lum("hairline"))
        # Text hierarchy: fg > muted > faint, all readable on bg.
        self.assertGreater(lum("fg"), lum("muted"))
        self.assertGreater(lum("muted"), lum("faint"))
        self.assertGreater(lum("faint"), lum("bg"))


class TestGeometryTokens(unittest.TestCase):
    def test_concentric_radius(self):
        self.assertEqual(app.concentric_radius(28, 14), 14)
        self.assertEqual(app.concentric_radius(14, 3), 11)
        self.assertEqual(app.concentric_radius(10, 20), 0)

    def test_radius_ladder(self):
        self.assertGreater(app.RADIUS["card"], app.RADIUS["panel"])
        self.assertGreater(app.RADIUS["panel"], app.RADIUS["control"])
        # Segmented pill stays concentric with its track (3px pad).
        self.assertEqual(
            app.concentric_radius(app.RADIUS["control"], 3), 11)

    def test_spacing_breathes(self):
        self.assertGreaterEqual(app.SPACE["page"], 36)
        scale = [app.SPACE[k] for k in
                 ("page", "section", "group", "item", "tight")]
        self.assertEqual(scale, sorted(scale, reverse=True))


class TestFontStack(unittest.TestCase):
    def test_prefers_system_sans(self):
        self.assertEqual(
            app.choose_font_family(app.FONT_STACK,
                                   {"Segoe UI", "DejaVu Sans"}),
            "Segoe UI")
        self.assertEqual(
            app.choose_font_family(app.FONT_STACK,
                                   {"Microsoft JhengHei UI"}),
            "Microsoft JhengHei UI")
        self.assertEqual(
            app.choose_font_family(app.FONT_STACK,
                                   {"SF Pro Display", "Segoe UI"}),
            "SF Pro Display")

    def test_fallback_when_nothing_installed(self):
        self.assertEqual(app.choose_font_family(app.FONT_STACK, set()),
                         app.FONT_STACK[-1])
        self.assertEqual(
            app.choose_font_family(app.FONT_NUM_STACK, {"Consolas"}),
            "Consolas")


if __name__ == "__main__":
    unittest.main()
