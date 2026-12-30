"""v3.10.436: themes checked (24 soft themes).

All 24 themes re-measured: text/muted/accent clear AA on
every surface.  Twelve bright More-row chips on the phone
left the white glyph at 3.1-3.9:1 (desktop was deepened in
v3.10.420, the phone was missed) and stood out against the
soft themes; every effective chip now clears 4.5:1.  Light
colour themes inherited the plain-light red/orange/green,
which as text on the tinted panel fell to 4.38-4.48:1
(caramel/plum); ink steps now, phone and desktop.  The
theme preview button uses the real accent-fg.
"""
import pathlib
import re
import unittest

import flashdrill as f
import flashdrill_app as a

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _lum(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _contrast(x, y):
    hi, lo = sorted((_lum(x), _lum(y)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


LIGHT_COLOUR = ["sakura", "matcha", "apricot", "lagoon",
                "lavender", "butter", "peach", "mint",
                "lemon", "blueberry", "rose", "caramel",
                "mist", "sage", "sand", "plum"]


class V310436Themes(unittest.TestCase):
    def test_every_effective_chip_clears_aa(self):
        css = read("mobile", "style.css")
        eff = {}
        for icon, chip in re.findall(
                r'\.more-row\[data-icon="(\w+)"\]'
                r'\{--chip:(#[0-9a-f]{6})', css):
            eff[icon] = chip
        self.assertEqual(len(eff), 27)
        for icon, chip in eff.items():
            self.assertGreaterEqual(
                _contrast("#ffffff", chip), 4.5,
                f"{icon} {chip}")

    def test_desktop_semantics_aa_on_every_panel(self):
        self.assertEqual(len(a.THEMES), 24)
        for name, t in a.THEMES.items():
            for ink in ("fg", "muted", "faint", "red",
                        "orange", "green", "teal", "accent"):
                for surf in ("bg", "panel", "card"):
                    self.assertGreaterEqual(
                        _contrast(t[ink], t[surf]), 4.5,
                        f"{name} {ink} on {surf}")
            self.assertGreaterEqual(
                _contrast(t["accent_fg"], t["accent"]), 4.5,
                name)
        for name in LIGHT_COLOUR:
            t = a.THEMES[name]
            self.assertEqual(t["red"], "#8f4a44", name)
            self.assertEqual(t["orange"], "#75603f", name)
            self.assertEqual(t["green"], "#3d654b", name)

    def test_mobile_light_colour_semantics_ink_steps(self):
        css = read("mobile", "style.css")
        layer = css[css.index("v3.10.436 theme check"):]
        for name in LIGHT_COLOUR:
            self.assertIn(f':root[data-theme="{name}"]', layer)
        self.assertIn(
            "--red:#8f4a44;--orange:#75603f;"
            "--green:#3d654b", layer)
        # Ink steps clear AA on the worst tinted panels.
        for ink in ("#8f4a44", "#75603f", "#3d654b"):
            for panel in ("#f5ecd8", "#f0e8ef"):
                self.assertGreaterEqual(
                    _contrast(ink, panel), 4.5)

    def test_preview_uses_real_accent_fg(self):
        js = read("mobile", "app.js")
        rows = re.findall(
            r'\{ id: "(\w+)",[^}]*accent: "(#[0-9a-f]+)", '
            r'accFg: "(#[0-9a-f]+)" \}', js)
        self.assertEqual(len(rows), 24)
        for tid, accent, acc_fg in rows:
            self.assertGreaterEqual(
                _contrast(acc_fg, accent), 4.5, tid)
            # Matches the mobile CSS token (desktop light
            # colour themes use #fdfdfd, phone #ffffff).
            css = read("mobile", "style.css")
            m = re.search(
                r':root\[data-theme="%s"\]\{([^}]*)\}' % tid,
                css)
            if m:
                token = re.search(
                    r'--accent-fg:(#[0-9a-f]+)', m.group(1))
                self.assertEqual(acc_fg, token.group(1), tid)
        self.assertIn("const accFg = th.accFg;", js)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)

if __name__ == "__main__":
    unittest.main()
