"""v3.10.384 eighteen themes with picker."""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def lum(hexcolor):
    c = [int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
         for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


class T(unittest.TestCase):
    def test_eighteen_themes_aa(self):
        self.assertEqual(len(app.THEMES), 24)
        for name, tokens in app.THEMES.items():
            self.assertEqual(set(tokens), set(app.THEMES["light"]), name)
            self.assertGreaterEqual(
                ratio(tokens["fg"], tokens["bg"]), 4.5, name)
            self.assertGreaterEqual(
                ratio(tokens["muted"], tokens["panel"]), 4.5, name)
            self.assertGreaterEqual(
                ratio(tokens["accent_fg"], tokens["accent"]), 4.5, name)
            self.assertEqual(app.normalize_theme(name), name)
        self.assertEqual(app.normalize_theme("bogus"), "light")

    def test_mobile_picker(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        html = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn('id="theme-grid"', html)
        self.assertIn("renderThemePicker", js)
        for tid in app.THEMES:
            if tid not in ("light",):
                self.assertIn(f'[data-theme="{tid}"]', css, tid)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
