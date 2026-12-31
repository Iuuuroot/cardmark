"""v3.10.468: themes re-checked — your pick is remembered.

Picking a colour theme on the phone while another tab saved
kept the theme but reverted the remembered per-side pick
(mergePendingProgress three-way keys had "theme" but not
"themeLight"/"themeDark"), so flipping to night and back
lost sakura.  An open More sheet also kept the old check
ring when the other tab picked a theme, and a junk saved
theme name like "constructor" read the head script's bgMap
as truthy (inherited property) and painted a bogus theme
for the first frame.
"""
import pathlib
import re
import unittest

import flashdrill
import flashdrill_app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
CSS = (ROOT / "mobile/style.css").read_text()


def _lum(hexc):
    rgb = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]


def _ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


class ThemeTable(unittest.TestCase):
    def test_24_themes_same_both_sides(self):
        rows = re.findall(
            r'\{ id: "(\w+)", zh: "[^"]+", en: "[^"]+", '
            r'dark: (true|false), bg: "(#[0-9a-f]{6})", '
            r'panel: "(#[0-9a-f]{6})", '
            r'accent: "(#[0-9a-f]{6})", '
            r'accFg: "(#[0-9a-f]{6})" \}', JS)
        self.assertEqual(len(rows), 24)
        self.assertEqual([r[0] for r in rows],
                         list(flashdrill_app.THEME_NAMES))
        for tid, dark, bg, panel, accent, acc_fg in rows:
            desk = flashdrill_app.THEMES[tid]
            self.assertEqual(desk["bg"], bg, tid)
            self.assertEqual(desk["panel"], panel, tid)
            self.assertEqual(desk["accent"], accent, tid)
            self.assertEqual(dark == "true",
                             tid in flashdrill_app.DARK_THEMES,
                             tid)
            # Accent button text clears AA in every theme.
            self.assertGreaterEqual(_ratio(acc_fg, accent),
                                    4.5, tid)
            # Head first-paint map agrees with the table.
            self.assertIn(f'{tid}:"{bg}"', HTML)
            # CSS block exists for every non-light theme.
            if tid != "light":
                self.assertIn(
                    f':root[data-theme="{tid}"]', CSS)

    def test_text_tokens_clear_aa(self):
        for tid, tokens in flashdrill_app.THEMES.items():
            for fg in ("fg", "muted", "faint"):
                for bg in ("bg", "panel"):
                    self.assertGreaterEqual(
                        _ratio(tokens[fg], tokens[bg]),
                        4.5, f"{tid} {fg} on {bg}")


class Wiring(unittest.TestCase):
    def test_merge_keys_carry_theme_memory(self):
        self.assertIn('"theme", "themeLight"', JS)
        self.assertIn('"themeDark", "mode"', JS)

    def test_storage_sync_refreshes_picker(self):
        at = JS.index('window.addEventListener("storage"')
        self.assertIn("renderThemePicker();",
                      JS[at:at + 12000])  # v3.10.545 handler grew

    def test_head_map_own_keys_only(self):
        self.assertIn(
            "Object.prototype.hasOwnProperty.call(bgMap, id)",
            HTML)
        self.assertIn("known(cached)", HTML)
        self.assertIn("known(saved.theme)", HTML)
        self.assertNotIn("bgMap[cached])", HTML)

    def test_apply_theme_normalises(self):
        self.assertIn("state.theme = cleanTheme(state.theme);",
                      JS)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
