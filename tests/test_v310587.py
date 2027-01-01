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
        script = """
const m = require("./mobile/app.js");
const band = m.localPhotoCards("data:whole", [], [
  {y:40,h:10,crop:"data:crop",context:"data:ctx"}], {});
if (band.length !== 0) throw new Error("strip");
const bare = m.localPhotoCards("data:whole", [], [], {});
if (bare.length !== 0) throw new Error("bare");
const typed = m.localPhotoCards("data:whole", [], [],
  {q:"apple", a:"蘋果"});
if (typed.length !== 1 || typed[0].q !== "apple" ||
    typed[0].tags.length) throw new Error("typed");
const ocr = m.localPhotoCards("data:whole", [
  {text:"apple 蘋果",x:0,y:0,w:1,h:1}], [], {});
if (ocr[0].q !== "apple" || ocr[0].a !== "蘋果" ||
    ocr[0].tags.length ||
    JSON.stringify(ocr).includes("whole"))
  throw new Error("ocr");
const vis = m.visibleTags(
  {tags:["auto","#AUTO","food"]}, "蘋果");
if (JSON.stringify(vis) !== '["food"]')
  throw new Error("visible " + vis);
console.log("ok");
"""
        out = subprocess.run(["node", "-e", script], cwd=ROOT,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
    def test_honest_toast_wiring(self):
        handler = JS[JS.index('$("photo-local")'):
                     JS.index('$("photo-auto")')]
        self.assertIn('showSheet("local-fallback-sheet")', handler)  # v646
        self.assertIn("不會拿圖片條冒充", JS)
        self.assertNotIn("contentBands(rowDark)", handler)
        self.assertIn('self._t("photo_local_none")', APP)
        self.assertIn("不會拿圖片條冒充", APP)
        self.assertNotIn('"tags": ["auto"]', APP)
        self.assertNotIn('tags: ["auto"]', JS)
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
            self.assertIn("Gemini photo cards", first)
if __name__ == "__main__":
    unittest.main()
