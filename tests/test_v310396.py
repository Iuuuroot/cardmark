"""v3.10.396: theme menu re-checked (24 soft themes).

Selected state reads at a glance (filled check badge + soft
ring, mobile + desktop), narrow phones keep two roomy
columns, and rebuilding the mobile grid no longer drops
keyboard focus.  Preview text follows the app language.
"""
import pathlib
import re
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _lum(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class V310396(unittest.TestCase):
    def test_focus_survives_grid_rebuild(self):
        js = read("mobile", "app.js")
        self.assertIn("b.dataset.theme = th.id", js)
        self.assertIn("grid.contains(focused)", js)
        self.assertIn("back.focus({ preventScroll: true })", js)

    def test_preview_follows_language(self):
        js = read("mobile", "app.js")
        self.assertIn('(en ? "Aa Card" : "Aa 字卡")', js)
        self.assertIn('(en ? "Start" : "開始")', js)

    def test_selected_badge_and_narrow_room(self):
        css = read("mobile", "style.css")
        self.assertIn(".theme-check{flex:none;width:24px", css)
        self.assertIn("background:var(--accent);"
                      "color:var(--accent-fg)}", css)
        self.assertIn("@media (max-width:380px){\n"
                      "  .theme-grid{gap:var(--space-3)}", css)
        app = read("flashdrill_app.py")
        self.assertIn('fill=COLORS["accent_fg"]', app)
        self.assertNotIn('label = label + "  ✓"', app)

    def test_all_24_themes_aa_and_soft(self):
        css = read("mobile", "style.css")
        blocks = {}
        for name, body in re.findall(
                r':root\[data-theme="(\w+)"\]\{([^}]*)\}', css):
            if "--bg:" in body:
                blocks[name] = body
        names = list(blocks)
        self.assertEqual(len(names), 23)  # + light :root = 24
        for name in names:
            v = dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{6})",
                                blocks[name]))
            self.assertGreaterEqual(
                _contrast(v["--fg"], v["--bg"]), 4.5, name)
            self.assertGreaterEqual(
                _contrast(v["--accent-fg"], v["--accent"]),
                4.5, name)
            self.assertGreaterEqual(
                _contrast(v["--accent"], v["--bg"]), 4.5, name)

    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))


if __name__ == "__main__":
    unittest.main()
