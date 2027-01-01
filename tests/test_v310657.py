"""v3.10.657: local card-making short steps + version single source."""
import json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V657(unittest.TestCase):
    def test_version_single_source(self):
        v = json.loads(read("package.json"))["version"]
        self.assertRegex(v, r"^3\.10\.\d+$")
        spots = {
            "pyproject.toml": r'version = "([0-9.]+)"',
            "flashdrill.py": r'__version__ = "([0-9.]+)"',
            "installer/cardmark.iss": r'#define MyAppVersion "([0-9.]+)"',
            "mobile/sw.js": r'cardmark-v([0-9.]+)',
        }
        for path, pat in spots.items():
            m = re.search(pat, read(path))
            self.assertIsNotNone(m, path)
            self.assertEqual(m.group(1), v, path)
        self.assertEqual(read("mobile/app.js").count('app_version: "%s"' % v), 2)
        for p in [".github/workflows/build-apk.yml", ".github/workflows/build-exe.yml"]:
            self.assertIn("v" + v + " —", read(p), p)
        self.assertTrue(read("CHANGELOG.md").split("## [")[1].startswith(v + "]"))
    def test_local_hint_short_steps(self):
        js = read("mobile/app.js")
        self.assertIn("1. 按本機做卡", js)
        self.assertIn("3. 確認後建立並測驗", js)
        self.assertIn("1. Tap Make on this device", js)
        self.assertNotIn("離線讀字引擎在這台裝置讀照片裡的文字做卡", js)
        self.assertIn("1. 按本機做卡", read("flashdrill_app.py"))
    def test_more_padding(self):
        block = read("mobile/style.css").split("v3.10.657")[1]
        for k in ["max(24px", ".more-group{padding:8px 24px}",
                  ".more-card .folder-hint{padding:8px 0}"]:
            self.assertIn(k, block)
        self.assertNotIn("touch-action:", block)
if __name__ == "__main__":
    unittest.main()
