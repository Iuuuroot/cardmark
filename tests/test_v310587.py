"""v3.10.587: local photo making is normal text cards only.

Real-device screenshot: still an image strip tagged #AUTO.
Phones without TextDetector fell through to ink bands.
Now no OCR text makes no card (honest toast), OCR text
makes plain text cards with no auto tag, and legacy auto
tags never show.
"""
import json, pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")

class LocalTextOnly(unittest.TestCase):
    def test_desktop_ocr_no_auto_tag(self):
        cards = f.ocr_text_cards(["apple 蘋果", "banana: 香蕉"])
        self.assertEqual([(c["q"], c["a"], c["tags"]) for c in cards],
                         [("apple", "蘋果", []),
                          ("banana", "香蕉", [])])
        self.assertNotIn("![photo]", json.dumps(cards))
    def test_mobile_no_ocr_no_strip(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)
    def test_honest_toast_wiring(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)
    def test_version_consistent(self):
        v = f.__version__
        self.assertEqual(json.loads((ROOT / "package.json")
                         .read_text())["version"], v)
        self.assertIn(f'version = "{v}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{v}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(f'app_version: "{v}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text()
            first = [l for l in text.splitlines()
                     if "- **v" in l][0]
            self.assertIn(f"v{v} —", first)
            self.assertIn("plain words", first)
if __name__ == "__main__":
    unittest.main()
