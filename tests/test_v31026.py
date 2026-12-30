import pathlib, re, unittest
import flashdrill
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31026(unittest.TestCase):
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
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.26]"):
                    log.index("## [3.10.25]")]
        self.assertIn("inline SVG", entry)
        self.assertIn("文字字形", entry)

    def test_glyph_icons_retired(self):
        html = read("mobile", "index.html")
        for glyph in ("☀", "☾", "★", "☆", "✗", "›", "⌄",
                      "←", "⋯", "＋"):
            self.assertNotIn(glyph, html, glyph)
        self.assertNotIn(">→</button>", html)
        js = read("mobile", "app.js")
        for name in ("sun", "arrowRight", "arrowLeft",
                     "chevronRight", "chevronDown", "plus",
                     "dots", "x"):
            self.assertIn(name + ":", js, name)
        self.assertIn("setStarIcon", js)
        self.assertIn('svgIcon("star",\n          d.favorite ? "filled" : "")', js)
        self.assertNotIn('themeLight: "☀', js)
        self.assertNotIn('next: "下一題 →"', js)

    def test_svg_spec_unified(self):
        js = read("mobile", "app.js")
        self.assertIn('viewBox="0 0 24 24"', js)
        self.assertIn('stroke-width="1.9"', js)
        css = read("mobile", "style.css")
        self.assertIn(".svg-icon.filled{fill:currentColor}", css)
        self.assertIn(".star .svg-icon{width:24px", css)
        html = read("mobile", "index.html")
        for m in re.finditer(r'<svg class="svg-icon[^>]*>', html):
            self.assertIn('viewBox="0 0 24 24"', m.group(0))
            self.assertIn('stroke-width="1.9"', m.group(0))

if __name__ == "__main__":
    unittest.main()
