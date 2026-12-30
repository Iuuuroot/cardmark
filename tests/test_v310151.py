"""v3.10.384: import previews debounce keystrokes.

Split/Quizlet preview reparsed the whole textarea on every
keystroke (~100-134ms at 20,000 lines, measured) — typing
in a large paste janked. Input events now coalesce through
the same 120ms debouncer as search; sheet open, separator
taps and confirm (which reparses itself) stay immediate.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class PreviewDebounceTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("debouncedSplit.schedule()", js)
        self.assertIn("debouncedQuizlet.schedule()", js)
        self.assertNotIn('$("split-text").addEventListener("input", refreshSplitPreview)', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
