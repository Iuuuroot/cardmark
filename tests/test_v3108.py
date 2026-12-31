import pathlib, re, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V3108(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
    def test_no_stale_blur_source(self):
        css = read("mobile/style.css")
        # Checker gap: no backdrop-filter may declare the old
        # blur14/22 saturate1.4/1.5 at the source any more.
        self.assertEqual(
            re.findall(r"backdrop-filter:blur\((?:14|22)px\)", css), [])
        self.assertEqual(
            re.findall(r"backdrop-filter:[^;]*saturate\(1\.[45]\)", css), [])
        for sel in [".folder-card", ".quizlet-card", ".mode-card",
                    ".more-card", "#blocks-page"]:
            self.assertIn(sel, css)
        self.assertGreaterEqual(css.count("var(--glass-blur)"), 30)
        self.assertIn("--glass-blur:blur(24px) saturate(1.6)", css)
    def test_drag_scrim_scales_from_spec(self):
        css = read("mobile/style.css")
        self.assertIn("blur(calc(24px * var(--sheet-scrim,1)))", css)
        self.assertIn("saturate(calc(1 + .6 * var(--sheet-scrim,1)))", css)
        self.assertNotIn("blur(calc(14px", css)
    def test_visual_viewport_throttled(self):
        js = read("mobile/app.js")
        self.assertIn('addEventListener("resize", schedule, { passive: true })', js)
        self.assertIn('addEventListener("scroll", schedule, { passive: true })', js)
        self.assertIn("requestAnimationFrame(apply)", js)
        self.assertIn("if (h === last) return;", js)
    def test_icons_reaudited(self):
        html = read("mobile/index.html"); css = read("mobile/style.css")
        used = set(re.findall(r'data-icon="([^"]+)"', html))
        self.assertEqual(len(used), 30)
        for name in used:
            self.assertRegex(
                css, rf'\[data-icon="{name}"\][^}}]*--glyph:url\("data:image/svg')
    def test_ios_floor_already_at_spec(self):
        css = read("mobile/style.css")
        self.assertIn("--control-h:48px", css)  # >= 44pt touch floor
        self.assertIn("--space-2:8px", css)
        self.assertIn("empty-state", css)
        self.assertIn("skeleton", css)
    def test_changelog_bilingual_honest(self):
        log = read("CHANGELOG.md")
        head = log.split("## [3.10.7]")[0]
        self.assertIn("## [3.10.12]", head)
        for owed in ["hit-test", "AAB", "Animator"]:
            self.assertIn(owed, head)
        self.assertIn("顯示答案", head)
if __name__ == "__main__":
    unittest.main()
