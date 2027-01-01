"""v3.10.652: offline TTS rate/anti-overlap, library tabs."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V652(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        for p in ["package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss"]:
            self.assertIn(v, read(p), p)
    def test_tts_and_library(self):
        html, src, css = read("mobile/index.html"), read("mobile/app.js"), read("mobile/style.css")
        for k in ['id="lib-tab-folders"','id="lib-tab-mistakes"','id="tts-rate-row"','data-rate="0.6"','data-rate="1.5"']:
            self.assertIn(k, html)
        self.assertIn("cardmark-tts-rate", src)
        self.assertIn("Math.max(0.6", src)
        self.assertIn("never overlap", src)
        self.assertIn("detectSpeechLanguage", src)
        block = css.split("v3.10.652")[1]
        self.assertNotIn("touch-action:", block)
        self.assertIn("function backActionPlan", src)
if __name__ == "__main__":
    unittest.main()
