import pathlib, re, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V3107(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
    def test_glass_spec(self):
        css = read("mobile/style.css")
        self.assertIn("blur(24px) saturate(1.6)", css)
        self.assertIn("--radius-sheet:28px", css)
        self.assertIn("--radius-group:22px", css)
        self.assertIn("--radius-chip:11px", css)
    def test_visual_viewport(self):
        js = read("mobile/app.js")
        self.assertIn("visualViewport", js)
        self.assertIn("--vvh", js)
    def test_all_icons_have_glyph(self):
        html = read("mobile/index.html"); css = read("mobile/style.css")
        used = set(re.findall(r'data-icon="([^"]+)"', html))
        self.assertEqual(len(used), 27)
        for name in used:
            self.assertIn(f'[data-icon="{name}"]', css, name)
            self.assertRegex(css, rf'\[data-icon="{name}"\][^}}]*--glyph:url\("data:image/svg')
    def test_glyph_uniform(self):
        css = read("mobile/style.css")
        glyphs = re.findall(r'--glyph:url\("data:image/svg\+xml,([^"]+)"\)', css)
        self.assertGreaterEqual(len(glyphs), 19)
        for g in glyphs:
            self.assertIn("0%200%2024%2024", g)
            self.assertIn("1.9", g)
    def test_changelog_bilingual_honest(self):
        log = read("CHANGELOG.md")
        head = log.split("## [3.10.6]")[0]
        self.assertIn("## [3.10.12]", head)
        self.assertIn("hit-test", head)
        self.assertIn("AAB", head)
if __name__ == "__main__":
    unittest.main()
