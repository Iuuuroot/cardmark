"""v3.9.0 iOS Fluid Interfaces regression (v3.9.1 scoped)."""
import pathlib, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class FluidPassTests(unittest.TestCase):
    def test_unified_sheet_entrance(self):
        css = read("mobile/style.css")
        # v3.9.1: entrance scoped to sheets that only faded;
        # other sheets keep their own spring entrance.
        self.assertIn("#backup-sheet .sheet-card", css)
        self.assertIn("transform:translate3d(0,28px,0);opacity:0", css)
        self.assertIn("#backup-sheet.show .sheet-card", css)
        self.assertIn('[id$="-sheet"] .sheet-card', css)  # v3.10.110 unified
    def test_no_sheet_bypasses_show_hide(self):
        js = read("mobile/app.js")
        self.assertNotIn('sheet").hidden =', js)
        for sid in ("exam-sheet","backup-sheet","goal-sheet",
                    "browser-sheet","sheet"):
            self.assertIn(f'showSheet("{sid}")', js)
    def test_spring_rebound_and_fades(self):
        css = read("mobile/style.css")
        self.assertIn("transition:transform .22s var(--fluid-switch)", css)
        self.assertIn("opacity .18s var(--fluid)", css)  # seg capsule
        self.assertIn("@keyframes img-in", css)
        self.assertIn("-webkit-font-smoothing:antialiased", css)
    def test_rules_kept(self):
        css = read("mobile/style.css")
        self.assertIn("html,body{overflow-x:clip}", css)
        self.assertIn("--icon-chip:36px", css)
        self.assertIn("--bg:#ffffff", css)
        self.assertIn("jf open huninn", css)
    def test_version_and_changelog(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        log = read("CHANGELOG.md")
        self.assertIn("## [3.9.0]", log)
        self.assertIn("只有", log.split("## [3.8.9]")[0])
if __name__ == "__main__":
    unittest.main()
