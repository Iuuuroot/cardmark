"""Headless tests for the v2.4.0 SF Symbols-grade icon system.

The contract: every glyph lives on the shared 24x24 design grid, one
stroke weight with round caps/joins, at most two tonal layers, a
fixed 16/18/20 size ladder, and concentric icon-badge geometry.
Controls reference glyphs only through the CONTROL_ICONS registry.
"""

import unittest

import flashdrill_app as app

REQUIRED_GLYPHS = {
    "doc", "folder", "book", "play", "restart", "stack", "clock",
    "missed", "tag", "shuffle", "reverse", "keyboard", "tortoise",
    "eye", "eye_slash", "grade_again", "grade_hard", "grade_good",
    "grade_easy", "chart", "export", "shield", "globe", "flame",
    "target", "cards", "complete", "question", "bulb", "checkmark",
}

PRIMITIVE_KINDS = {"line", "curve", "rect", "oval", "arc", "dot", "fill"}


def primitive_points(kind, data):
    """All design-grid (x, y) anchor points of one primitive."""
    if kind in ("line", "curve", "fill"):
        return list(data)
    if kind in ("rect", "oval", "arc"):
        x, y, w, h = data[:4]
        return [(x, y), (x + w, y + h)]
    if kind == "dot":
        x, y, r = data
        return [(x - r, y - r), (x + r, y + r)]
    raise AssertionError(f"unknown primitive {kind!r}")


class TestIconRegistry(unittest.TestCase):
    def test_required_glyphs_present(self):
        self.assertTrue(REQUIRED_GLYPHS <= set(app.ICONS),
                        REQUIRED_GLYPHS - set(app.ICONS))

    def test_control_icons_resolve(self):
        for control, glyph in app.CONTROL_ICONS.items():
            self.assertIn(glyph, app.ICONS, f"{control} -> {glyph}")

    def test_every_glyph_is_used_or_registered(self):
        # No orphan artwork: each glyph serves a control or is the
        # play symbol reserved for start affordances.
        used = set(app.CONTROL_ICONS.values()) | {"play"}
        self.assertEqual(set(app.ICONS), used)

    def test_primitives_well_formed(self):
        for name, primitives in app.ICONS.items():
            self.assertTrue(primitives, name)
            for kind, data, layer in primitives:
                self.assertIn(kind, PRIMITIVE_KINDS, name)
                self.assertIn(layer, (0, 1), name)

    def test_coordinates_stay_on_grid(self):
        for name, primitives in app.ICONS.items():
            for kind, data, _layer in primitives:
                for x, y in primitive_points(kind, data):
                    self.assertGreaterEqual(x, 0, f"{name} x={x}")
                    self.assertLessEqual(x, app.ICON_GRID, f"{name} x={x}")
                    self.assertGreaterEqual(y, 0, f"{name} y={y}")
                    self.assertLessEqual(y, app.ICON_GRID, f"{name} y={y}")

    def test_primary_layer_always_present(self):
        for name, primitives in app.ICONS.items():
            self.assertTrue(any(layer == 0 for _, _, layer in primitives),
                            name)


class TestIconGeometryTokens(unittest.TestCase):
    def test_single_stroke_round_terminals(self):
        self.assertEqual(app.ICON_GRID, 24.0)
        self.assertGreaterEqual(app.ICON_STROKE, 1.75)
        self.assertLessEqual(app.ICON_STROKE, 2.0)
        self.assertEqual(app.ICON_CAP, "round")
        self.assertEqual(app.ICON_JOIN, "round")

    def test_size_ladder(self):
        self.assertEqual(app.ICON_SIZES, (16, 18, 20))

    def test_badge_radius_is_concentric(self):
        self.assertEqual(
            app.icon_badge_radius(),
            app.concentric_radius(app.ICON_BADGE_SIZE / 2.0,
                                  app.ICON_BADGE_PAD))
        self.assertGreater(app.icon_badge_radius(), 0)
        self.assertLess(app.icon_badge_radius(),
                        app.ICON_BADGE_SIZE / 2.0)

    def test_scaled_primitives_centred_and_bounded(self):
        for size in app.ICON_SIZES:
            for name in app.ICONS:
                for kind, coords, _layer in \
                        app.scaled_icon_primitives(name, size):
                    points = []
                    if kind in ("line", "curve", "fill"):
                        points = list(coords)
                    elif kind in ("rect", "oval", "arc"):
                        x, y, w, h = coords[:4]
                        points = [(x, y), (x + w, y + h)]
                    elif kind == "dot":
                        x, y, r = coords
                        points = [(x - r, y - r), (x + r, y + r)]
                    for x, y in points:
                        self.assertLessEqual(abs(x), size / 2 + 0.01,
                                             f"{name}@{size}")
                        self.assertLessEqual(abs(y), size / 2 + 0.01,
                                             f"{name}@{size}")

    def test_scaling_is_linear(self):
        small = app.scaled_icon_primitives("eye", 16)
        large = app.scaled_icon_primitives("eye", 20)
        self.assertEqual(len(small), len(large))
        (kind_s, coords_s, _), (kind_l, coords_l, _) = small[0], large[0]
        self.assertEqual(kind_s, kind_l)
        for (xs, ys), (xl, yl) in zip(coords_s, coords_l):
            self.assertAlmostEqual(xl, xs * 20 / 16)
            self.assertAlmostEqual(yl, ys * 20 / 16)


if __name__ == "__main__":
    unittest.main()
