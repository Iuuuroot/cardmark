"""v3.10.385: dynamic version in tests, accurate release notes."""
import pathlib
import re
import unittest

import flashdrill as f

_V = f.__version__
ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310385(unittest.TestCase):
    def test_version_format(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

    def test_no_hardcoded_version_in_tests(self):
        # Future bumps must not require editing 400+ test files:
        # no test may hard-code the current version literal in an
        # assertion (docstrings/comments/css markers exempt).
        pat = re.compile(r"assert.*[\"']" + re.escape(_V) + r"[\"']")
        offenders = []
        for p in (ROOT / "tests").glob("test_*.py"):
            for i, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
                if pat.search(ln):
                    offenders.append(f"{p.name}:{i}")
        self.assertEqual(offenders, [])

    def test_release_notes_match_features(self):
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            first = body.split("- **v", 1)[1].split("\n")[0]
            self.assertTrue(first.startswith(_V), wf)
            self.assertNotIn("suspended due", first, wf)
            self.assertIn("suspend removed", first, wf)

    def test_mc_rhythm_unchanged(self):
        js = read("mobile", "app.js")
        self.assertIn("const MC_FEEDBACK_OK_MS = 900;", js)
        self.assertIn("const MC_FEEDBACK_WRONG_MS = 1200;", js)

    def test_icon_clipping_guard(self):
        css = read("mobile", "style.css")
        self.assertIn(".svg-icon,button svg{flex:none;overflow:visible}", css)
