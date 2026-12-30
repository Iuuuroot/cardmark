"""v3.10.384: theme switch crossfades colours only.

html.theme-switching * transitioned box-shadow (full-DOM
paint storm on list screens) and transform !important,
which hijacked in-flight springs (sheet rise, seg capsule,
press rebound) into a .34s press curve mid-toggle. Colours
and opacity still crossfade .32s together.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ThemeSwitchTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        i = css.index("html.theme-switching,html.theme-switching *")
        seg = css[i:i + 320]
        self.assertIn("background-color .32s", seg)
        self.assertNotIn("box-shadow", seg)
        self.assertNotIn("transform", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
