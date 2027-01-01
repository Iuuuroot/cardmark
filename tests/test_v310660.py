"""v3.10.660: no hard-coded version assertions in v3106xx tests."""
import glob, json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V660(unittest.TestCase):
    def test_no_hardcoded_version_asserts(self):
        bad = []
        for f in sorted(glob.glob(str(ROOT / "tests/test_v3106*.py"))):
            s = pathlib.Path(f).read_text(encoding="utf-8")
            if re.search(r'assertEqual\(\w+, "3\.10\.\d+"\)', s): bad.append(f)
            if re.search(r"""assertIn\(['"]app_version: "3\.10\.\d+""", s): bad.append(f)
        self.assertEqual(bad, [])
    def test_version_single_source(self):
        v = json.loads(read("package.json"))["version"]
        self.assertTrue(v.startswith("3.10."))
        for spot in [f'__version__ = "{v}"', f'version = "{v}"',
                     f'#define MyAppVersion "{v}"',
                     f'cardmark-v{v}', f'app_version: "{v}"']:
            self.assertTrue(any(spot in read(p) for p in
                ["flashdrill.py", "pyproject.toml", "installer/cardmark.iss",
                 "mobile/sw.js", "mobile/app.js"]), spot)
        self.assertTrue(read("CHANGELOG.md").split("## [")[1].startswith(v + "]"))
if __name__ == "__main__":
    unittest.main()
