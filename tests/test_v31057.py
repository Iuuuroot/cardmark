"""v3.10.74: four working modes only."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FourModesTests(unittest.TestCase):
    def test_only_four_tiles(self):
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        for keep in ("learn-mode","mc-mode","exam-mode","match-mode"):
            self.assertIn(f'id="{keep}"', html)
        for gone in ("write-mode","spell-mode","dictation-mode",
                     "test-mode","blocks-mode","sprint-mode"):
            self.assertNotIn(f'id="{gone}"', html)
        self.assertIn("mode-tile-sub", html)
    def test_no_dead_entry_refs(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        for gone in ("write-mode","spell-mode","dictation-mode",
                     "test-mode","blocks-mode","sprint-mode"):
            self.assertNotIn(gone, js)
    def test_test_kind_selector_scoped(self):
        # Gemini-confirmed crash: scheduler buttons share
        # .test-kind; unscoped selector crashed openTestSheet.
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertNotIn('querySelectorAll(".test-kind")', js)
        self.assertIn('#test-kind-grid .test-kind', js)
    def test_desktop_entries_removed(self):
        app = (ROOT/"flashdrill_app.py").read_text(encoding="utf-8")
        for gone in ("btn_write","btn_spell","btn_dictation",
                     "btn_test","btn_blocks","btn_sprint"):
            self.assertNotIn(gone, app)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
