"""v3.10.420: every icon checked — contrast, bounds, presence."""
import pathlib
import re
import unittest

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
HTML = (ROOT / "mobile/index.html").read_text()


def contrast_vs_white(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return 1.05 / (lum + 0.05)


def glyph_bbox(primitives):
    points = []
    for kind, data, _layer in primitives:
        if kind in ("line", "curve", "fill"):
            points += list(data)
        elif kind in ("rect", "oval", "arc"):
            x, y, w, h = data[:4]
            points += [(x, y), (x + w, y + h)]
        elif kind == "dot":
            x, y, r = data
            points += [(x - r, y - r), (x + r, y + r)]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


class IconAudit(unittest.TestCase):
    def test_desktop_more_chips_clear_white_contrast(self):
        # White glyph on every More chip clears 4.5:1
        # (folder_open was ~1.7:1, orange/green ~2:1).
        for key, chip in app.MORE_CHIP_COLORS.items():
            self.assertGreaterEqual(
                contrast_vs_white(chip), 4.5, f"{key} {chip}")

    def test_desktop_glyphs_inside_stroke_safe_area(self):
        # Anchors plus half the stroke stay on the 24 grid,
        # so no glyph paints past its box.
        half = app.ICON_STROKE / 2
        for name, primitives in app.ICONS.items():
            x0, y0, x1, y1 = glyph_bbox(primitives)
            self.assertGreaterEqual(x0, half - 0.01, name)
            self.assertGreaterEqual(y0, half - 0.01, name)
            self.assertLessEqual(x1, app.ICON_GRID - half + 0.01,
                                 name)
            self.assertLessEqual(y1, app.ICON_GRID - half + 0.01,
                                 name)
        # The two that hugged the edge are centred now.
        self.assertLessEqual(glyph_bbox(app.ICONS["cards"])[3],
                             20.5)
        self.assertLessEqual(glyph_bbox(app.ICONS["speaker"])[2],
                             20.5)

    def test_mobile_icons_all_present_and_bounded(self):
        # Every More row has a CSS glyph, and vice versa.
        html_icons = set(re.findall(r'data-icon="([^"]+)"', HTML))
        css_icons = set(re.findall(
            r'\.more-row\[data-icon="([^"]+)"\]', CSS))
        self.assertEqual(html_icons, css_icons)
        self.assertEqual(len(html_icons), 30)
        # Registry glyphs keep a safe margin from the
        # viewBox edge (stroke 1.9, half is 0.95).
        registry = re.search(
            r"const SVG_ICON_PATHS = \{(.*?)\n\};", JS, re.S)
        names = re.findall(r"^\s{2}(\w+):", registry.group(1),
                           re.M)
        self.assertEqual(len(names), 34)
        self.assertIn('chart: \'<path d="M4 20V10M10 20V4'
                      'M16 20v-8M21 20H3"/>\'', JS)
        self.assertNotIn("M22 20H2", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
