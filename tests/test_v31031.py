import pathlib, re, unittest
import flashdrill
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

def luminance(hexcolor):
    h = hexcolor.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)

def theme_tokens(css, selector):
    # Cascade: later :root layers override earlier ones, so
    # apply every matching block in source order and keep
    # the effective value (v3.10.74: the first block alone
    # was shadowed by the contrast layer at style.css:1465).
    tokens = {}
    for block in re.findall(
            re.escape(selector.rstrip("{")) + r"\{([^}]*)\}",
                            css):
        tokens.update(re.findall(
            r"--([\w-]+):(#[0-9a-fA-F]{6})", block))
    return tokens

class V31031(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index(f"## [{_V}]"):
                    log.index("## [3.10.30]")]
        self.assertIn("--faint", entry)
        self.assertIn("4.5:1", entry)

    def test_text_tokens_clear_aa_on_every_surface(self):
        css = read("mobile", "style.css")
        themes = {
            "light": theme_tokens(css, ":root{"),
            "night": theme_tokens(css, ':root[data-theme="night"]{'),
        }
        for name, tokens in themes.items():
            for fg in ("fg", "muted", "faint",
                       "red", "orange", "green", "teal",
                       "red-ink", "orange-ink",
                       "green-ink", "teal-ink"):
                for bg in ("bg", "panel", "badge"):
                    ratio = contrast(tokens[fg], tokens[bg])
                    self.assertGreaterEqual(
                        ratio, 4.5,
                        f"{name} --{fg} {tokens[fg]} on --{bg} "
                        f"{tokens[bg]} is {ratio:.2f}:1 (< 4.5)")
        # faint stays lighter than muted in the light theme,
        # so the label hierarchy is unchanged.
        light = themes["light"]
        self.assertGreater(luminance(light["faint"]),
                           luminance(light["muted"]))

    def test_desktop_tokens_synced(self):
        app = read("flashdrill_app.py")
        for hexcolor in ("#66676d", "#a15651", "#84673e",
                         "#4b755b", "#5d6d81", "#a7a7b0"):
            self.assertIn(hexcolor, app)
        for stale in ("#a9824f", "#76777c",
                      "#6b6c71", "#9a9aa2"):
            self.assertNotIn(stale, read("mobile", "style.css"))
            self.assertNotIn(stale, app)

    def test_icons_still_unified(self):
        html = read("mobile", "index.html")
        for svg in re.findall(r"<svg[^>]*>", html):
            if "plan-ring" in svg or "stats-ring" in svg:
                continue
            self.assertIn('viewBox="0 0 24 24"', svg)
            self.assertIn('stroke-width="1.9"', svg)

if __name__ == "__main__":
    unittest.main()
