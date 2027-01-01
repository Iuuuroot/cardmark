"""v3.10.572: OCR text becomes the card; theme switch scoped."""
import json, pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")

class OcrTextCards(unittest.TestCase):
    def test_desktop_pairs_in_order(self):
        cards = f.ocr_text_cards([
            "banana: 香蕉", "apple 蘋果",
            "What is H2O?", "Water",
            "Q: capital of Taiwan", "A: Taipei"])
        self.assertEqual([(c["q"], c["a"]) for c in cards], [
            ("banana", "香蕉"), ("apple", "蘋果"),
            ("What is H2O?", "Water"),
            ("capital of Taiwan", "Taipei")])
        self.assertNotIn("![photo]", json.dumps(cards))
    def test_context_cloze(self):
        cards = f.ocr_text_cards([
            "first line here", "second line here",
            "third line here"])
        self.assertTrue(any("____" in c["q"] and
                            c["a"] == "second line here"
                            for c in cards))
    def test_mobile_mirror_no_whole_photo(self):
        script = """
const m = require("./mobile/app.js");
const cards = m.localPhotoCards("data:whole", [
  {text:"apple 蘋果",x:0,y:0,w:1,h:1}], [], {});
if (cards[0].q !== "apple" || cards[0].a !== "蘋果" ||
    JSON.stringify(cards).includes("whole"))
  throw new Error("ocr");
const band = m.localPhotoCards("data:whole", [], [
  {y:40,h:10,crop:"data:crop",context:"data:ctx",
   occY:33.3,occH:33.3}], {});
if (band.length !== 0) throw new Error("band");  // v587
console.log("ok");
"""
        out = subprocess.run(["node", "-e", script], cwd=ROOT,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
    def test_desktop_tesseract_path(self):
        # v3.10.643: desktop OCR moved to cardmark_ocr
        # (bundled engine first, then PATH).
        self.assertIn("cardmark_ocr.available_engine()", APP)
        self.assertIn("cardmark_ocr.recognize_image(", APP)
        self.assertIn("def _finish_text_cards(self", APP)
        self.assertIn("format_text_card(", APP)

class ThemePerf(unittest.TestCase):
    def test_scoped_transition(self):
        self.assertNotIn("html.theme-switching *{", CSS)
        self.assertIn("html.theme-switching body", CSS)
        self.assertIn("background-color .22s", CSS)
    def test_no_full_render_on_pick(self):
        self.assertIn("function refreshAfterTheme()", JS)
        self.assertIn("syncedTheme", JS)
        pick = JS[JS.index('b.addEventListener("click", () => {\n        if (state.theme === th.id)'):]
        self.assertIn("refreshAfterTheme();", pick[:600])
        self.assertNotIn("refreshAfterLangTheme();", pick[:600])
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
