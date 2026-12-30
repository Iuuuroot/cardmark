"""v3.10.387: plain import/export errors, Gemini offline guidance."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310387(unittest.TestCase):
    def test_import_error_kinds_plain(self):
        js = read("mobile", "app.js")
        for kind in ("newer", "empty", "big", "nocode"):
            self.assertIn(f'return "{kind}"', js)
        for key in ("importErrorNewer", "importErrorEmpty",
                    "importErrorBig", "importErrorNocode"):
            self.assertGreaterEqual(js.count(key), 2)  # zh + en
        self.assertIn("先更新 CardMark", js)
        self.assertIn("不把你現在的資料清掉", js)
    def test_gemini_offline_points_to_local(self):
        js = read("mobile", "app.js")
        self.assertIn("geminiOffline", js)
        self.assertIn("navigator.onLine === false", js)
        self.assertIn("改用本機做卡", js)
        app = read("flashdrill_app.py")
        self.assertIn('GeminiError("network")', app)
        self.assertIn("gemini_offline", app)
    def test_markdown_export_confirms(self):
        js = read("mobile", "app.js")
        self.assertIn('toast(t("deckExported"))', js)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}", read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
