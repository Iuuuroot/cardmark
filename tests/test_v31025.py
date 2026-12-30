import pathlib, re, unittest
import flashdrill
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31025(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertEqual(flashdrill.__version__, "3.10.165")
        self.assertIn('version = "3.10.165"', read("pyproject.toml"))
        self.assertIn('"version": "3.10.165"', read("package.json"))
        self.assertIn("cardmark-v3.10.165", read("mobile", "sw.js"))
        self.assertIn('app_version: "3.10.165"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], "3.10.165", wf)
            self.assertLessEqual(len(notes), 8, wf)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.25]"):
                    log.index("## [3.10.24]")]
        self.assertIn("elementFromPoint", entry)
        self.assertIn("shuffle", entry)
        self.assertIn("洗牌", entry)

    def test_shuffle_on_visible(self):
        css = read("mobile", "style.css")
        self.assertIn(".modes .mode.on:not(.scope)"
                      "{background:var(--accent)}", css)

    def test_safe_area_and_tabular(self):
        css = read("mobile", "style.css")
        for inset in ("safe-area-inset-top",
                      "safe-area-inset-left",
                      "safe-area-inset-right"):
            self.assertIn(inset, css)
        self.assertIn("prefers-reduced-transparency", css)
        self.assertIn(".dashboard strong", css)

    def test_hit_test_harness_present(self):
        harness = read("tests", "hit_test.mjs")
        self.assertIn("elementFromPoint", harness)
        self.assertIn("deck-sheet", harness)

if __name__ == "__main__":
    unittest.main()
