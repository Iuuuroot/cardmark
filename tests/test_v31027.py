import pathlib, re, unittest
import flashdrill
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31027(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
        log = read("CHANGELOG.md")
        entry = log[log.index(f"## [{_V}]"):
                    log.index("## [3.10.26]")]
        self.assertIn("Node 20", entry)
        self.assertIn("23,759,610", entry)

    def test_actions_off_node20_runtime(self):
        # Latest stable majors verified 2026-12-29 against
        # each action's GitHub releases.
        expect = {
            "actions/checkout": "v7",
            "actions/setup-node": "v7",
            "actions/setup-java": "v6",
            "actions/upload-artifact": "v7",
            "actions/setup-python": "v7",
            "softprops/action-gh-release": "v3",
        }
        seen = set()
        for wf in ("build-apk.yml", "build-exe.yml",
                   "build-aab.yml"):
            body = read(".github", "workflows", wf)
            for name, ver in re.findall(
                    r"uses:\s*([\w./-]+)@(v\d+)", body):
                seen.add(name)
                self.assertEqual(ver, expect[name],
                                 f"{wf}: {name}@{ver}")
        self.assertEqual(seen, set(expect))

    def test_no_stale_aab_owed_wording(self):
        for wf in ("build-apk.yml", "build-exe.yml",
                   "build-aab.yml"):
            body = read(".github", "workflows", wf)
            self.assertNotIn("AAB dispatch and user", body, wf)
            self.assertNotIn("hit-test/AAB/", body, wf)
            self.assertNotIn("AAB dispatch 與", body, wf)
            self.assertNotIn("hit-test/AAB/真機", body, wf)

if __name__ == "__main__":
    unittest.main()
