"""v3.10.656: roomier type, bottom bar hides over sheets."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V656(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        for p in ["package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss","mobile/app.js"]:
            self.assertIn(v, read(p), p)
        for p in [".github/workflows/build-apk.yml",".github/workflows/build-exe.yml"]:
            self.assertIn("Roomier type", read(p), p)
    def test_roomier(self):
        block = read("mobile/style.css").split("v3.10.656")[1]
        for k in ["letter-spacing:.02em","line-height:1.65","min-height:64px",
                  "font-size:13px","body.sheet-open .bottom-nav",
                  "visibility:hidden","104px"]:
            self.assertIn(k, block)
        self.assertNotIn("touch-action:", block)
if __name__ == "__main__":
    unittest.main()
