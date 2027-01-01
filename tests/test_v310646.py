"""v3.10.646: unsupported-device fallback + icon crops."""
import pathlib, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))
import cardmark_ocr

class FallbackCopyTest(unittest.TestCase):
    def test_plain_next_steps(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("localFallbackKind", js)
        self.assertIn("沒有內建讀字功能", js)
        self.assertIn("貼上文字，自動切成字卡", js)
        self.assertIn("自己在照片上框住答案", js)
        self.assertIn("改用 Gemini 自動做卡（會上傳）", js)
        self.assertIn("no built-in word reading", js)
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        for i in ("local-fallback-sheet","local-fallback-paste",
                  "local-fallback-box","local-fallback-gemini"):
            self.assertIn(f'id="{i}"', html)
    def test_wasm_decision_recorded(self):
        design = (ROOT/"DESIGN.md").read_text(encoding="utf-8")
        self.assertIn("Tesseract WASM evaluated, not bundled", design)
    def test_version_bumped(self):
        import flashdrill as _f; self.assertIn(chr(34)+_f.__version__+chr(34), (ROOT/"package.json").read_text())
        import flashdrill as _f; self.assertIn("cardmark-v"+_f.__version__, (ROOT/"mobile/sw.js").read_text())
    def test_scroll_repair_untouched(self):
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        layer = css.split("v3.10.644 scroll repair")[1]
        self.assertIn("overflow-y:visible", layer)

class IconRegionTest(unittest.TestCase):
    def _image(self, draw_icon=True):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (600, 400), "white")
        d = ImageDraw.Draw(img)
        if draw_icon:
            d.rectangle([40, 40, 140, 140], fill="black")
            d.ellipse([60, 60, 120, 120], fill="white")
        d.text((220, 60), "apple", fill="black")
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        img.save(tmp.name); return pathlib.Path(tmp.name)
    def test_icon_detected_and_cropped(self):
        path = self._image()
        boxes = [cardmark_ocr.OCRBox("apple", 220, 60, 80, 24, 95)]
        regions = cardmark_ocr._detect_visual_regions(path, boxes)
        self.assertTrue(regions)
        self.assertLess(regions[0].x, 80)
        with tempfile.TemporaryDirectory() as td:
            crop = cardmark_ocr.crop_region(path, regions[0], td)
            self.assertTrue(crop.exists())
            uri = cardmark_ocr._icon_data_uri(str(crop))
            self.assertTrue(uri.startswith("data:image/png;base64,"))
    def test_blank_page_no_fake_icon(self):
        from PIL import Image
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        Image.new("RGB", (600, 400), "white").save(tmp.name)
        self.assertEqual(
            cardmark_ocr._detect_visual_regions(pathlib.Path(tmp.name), []), [])
if __name__ == "__main__":
    unittest.main()
