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

def effective_tokens(css, night=False):
    # Apply every :root layer in source order; night also
    # matches plain :root, then its own layers override.
    # (v3.10.74: parsing only the first block measured
    # values shadowed by the layer at style.css:1465.)
    layers = re.findall(
        r"(:root(?:\[data-theme=\"night\"])?)\{([^}]*)\}", css)
    tokens = {}
    # Specificity: :root[data-theme] beats plain :root
    # regardless of source order, so plain layers apply
    # first (in order), then night layers (in order).
    for want_night in (False, True):
        if want_night and not night:
            continue
        for selector, block in layers:
            if ("night" in selector) == want_night:
                tokens.update(re.findall(
                    r"--([\w-]+):(#[0-9a-fA-F]{6})", block))
    return tokens

class V31032(unittest.TestCase):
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
                    log.index("## [3.10.31]")]
        self.assertIn("--faint", entry)
        self.assertIn("4.5:1", entry)
        self.assertIn("有效值", entry)

    def test_effective_values_are_the_override_layer(self):
        css = read("mobile", "style.css")
        light = effective_tokens(css)
        night = effective_tokens(css, night=True)
        self.assertEqual(light["faint"], "#66676d")
        self.assertEqual(light["orange"], "#8a6535")
        self.assertEqual(night["faint"], "#a7a7b0")
        # No shadowed first-layer values remain anywhere.
        for stale in ("#6b6c71", "#9a9aa2"):
            self.assertNotIn(stale, css)

    def test_effective_tokens_clear_aa_incl_inks(self):
        css = read("mobile", "style.css")
        themes = {"light": effective_tokens(css),
                  "night": effective_tokens(css, night=True)}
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
            # Ink steps also clear AA on track/mode, where
            # the grade fills themselves do not (by design).
            for fg in ("red-ink", "orange-ink",
                       "green-ink", "teal-ink"):
                for bg in ("mode", "track"):
                    ratio = contrast(tokens[fg], tokens[bg])
                    self.assertGreaterEqual(
                        ratio, 4.5,
                        f"{name} --{fg} on --{bg} "
                        f"is {ratio:.2f}:1 (< 4.5)")

    def test_desktop_aligned_with_mobile_effective(self):
        app = read("flashdrill_app.py")
        for hexcolor in ("#66676d", "#a7a7b0"):
            self.assertIn(hexcolor, app)
        for stale in ("#6b6c71", "#9a9aa2"):
            self.assertNotIn(stale, app)
        # Explicit difference: desktop orange stays the
        # desaturated #84673e (saturation < 0.55 per
        # test_design) instead of mobile effective
        # #8a6535 (saturation 0.62); both clear AA.
        self.assertIn('"orange": "#84673e"', app)
        for bg in ("#ffffff", "#f7f7f8", "#efeff1"):
            self.assertGreaterEqual(
                contrast("#84673e", bg), 4.5)

    def test_icons_still_unified(self):
        html = read("mobile", "index.html")
        for svg in re.findall(r"<svg[^>]*>", html):
            if "plan-ring" in svg or "stats-ring" in svg:
                continue
            self.assertIn('viewBox="0 0 24 24"', svg)
            self.assertIn('stroke-width="1.9"', svg)

if __name__ == "__main__":
    unittest.main()
