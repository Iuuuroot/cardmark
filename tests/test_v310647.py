"""v3.10.647: bundled phone OCR + Gemini key guide."""
import json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent

class BundledOcrTest(unittest.TestCase):
    def test_engine_wired_and_lazy(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        for needle in ("builtinOcrBlocks", "ocrEnginePlan",
                       "ocrVariantPlan", "tesseractBlocks",
                       "ocr/tesseract.min.js", "chi_tra",
                       "本機讀字中"):
            self.assertIn(needle, js)
        # lazy: engine script is created on tap, not in shell
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        self.assertNotIn("ocr/tesseract.min.js", html)
        sw = (ROOT/"mobile/sw.js").read_text(encoding="utf-8")
        self.assertIn("cardmark-ocr-v1", sw)
        self.assertNotIn("ocr/tesseract.min.js\",", sw.split("SHELL")[1].split("]")[0])
    def test_ci_bundles_official_assets(self):
        yml = (ROOT/".github/workflows/build-apk.yml").read_text(encoding="utf-8")
        for needle in ("Bundle offline OCR engine",
                       "tesseract.js-core", "tessdata_fast",
                       "chi_tra.traineddata", "eng.traineddata",
                       "LICENSE"):
            self.assertIn(needle, yml)
        pkg = json.loads((ROOT/"package.json").read_text())
        self.assertEqual(pkg["dependencies"]["tesseract.js"], "6.0.1")
    def test_local_never_uploads_copy(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("本機做卡（不上傳）", js)
        self.assertIn("內建的離線讀字引擎", js)

class GeminiGuideTest(unittest.TestCase):
    def test_step_by_step_honest_paste_key(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        for needle in ("怎麼取得 Key", "這是貼 Key，不是登入",
                       "Google AI Studio", "Create API key",
                       "加密存在這台裝置", "How to get a key"):
            self.assertIn(needle, js)
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        for i in ("gemini-guide-sheet", "gemini-guide-open",
                  "gemini-guide-open-studio", "gemini-guide-paste"):
            self.assertIn(f'id="{i}"', html)
    def test_version_bumped(self):
        import sys; sys.path.insert(0, str(ROOT))
        import flashdrill as _f
        self.assertRegex(_f.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn("cardmark-v"+_f.__version__,
                      (ROOT/"mobile/sw.js").read_text())
    def test_exe_ci_installs_pillow_before_tests(self):
        yml = (ROOT/".github/workflows/build-exe.yml").read_text(encoding="utf-8")
        self.assertLess(yml.index("pip install --upgrade pyinstaller pillow"),
                        yml.index("Run unit tests"))
    def test_scroll_repair_untouched(self):
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        layer = css.split("v3.10.644 scroll repair")[1]
        self.assertIn("overflow-y:visible", layer)

if __name__ == "__main__":
    unittest.main()
