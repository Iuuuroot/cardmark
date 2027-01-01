"""v3.10.653: exam scope/kind, weak-first match, backup clarity."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V653(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        for p in ["package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss"]:
            self.assertIn(v, read(p), p)
    def test_phase3(self):
        html, src, css = read("mobile/index.html"), read("mobile/app.js"), read("mobile/style.css")
        for k in ['data-exam-scope="all"','data-exam-kind="truefalse"','id="exam-statement"','backupHint']:
            self.assertIn(k, html)
        for k in ["weakFirstCards","examScopeCards","examKindList","matchWeakFirst","retryMissed"]:
            self.assertIn(k, src)
        block = css.split("v3.10.653")[1]
        self.assertNotIn("touch-action:", block)
        self.assertIn("function backActionPlan", src)
if __name__ == "__main__":
    unittest.main()
