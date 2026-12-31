"""v3.10.606: Windows EXE build — CRLF checkout.

The v601 Build Windows EXE run failed 1 of 3581 unit tests:
test_v310601.test_mobile_mirror runs the whole
tests/test_mobile.mjs, whose multi-line source assertions
spell lines with LF, while a Windows checkout
(core.autocrlf) rewrites text files to CRLF. Reproduced
locally by converting a copy of the tree to CRLF: exactly
the v601 (and v602) mobile-mirror tests failed at the
sheet-card padding assertion in test_mobile.mjs.

Fix: test_mobile.mjs normalises CRLF to LF when it reads
source files, and .gitattributes pins text files to LF on
every checkout.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class WindowsCrlfTest(unittest.TestCase):
    def test_mobile_test_normalises_crlf_on_read(self):
        js = read("tests", "test_mobile.mjs")
        self.assertIn('r.replace(/\\r\\n/g, "\\n")', js)
        self.assertIn("fsDefault.readFileSync =", js)
        self.assertIn("const _rfs = (...a) => _lf(_rfsRaw(...a));",
                      js)

    def test_gitattributes_pins_lf(self):
        ga = read(".gitattributes")
        for pat in ("*.py", "*.js", "*.mjs", "*.css",
                    "*.html", "*.md", "*.json", "*.toml",
                    "*.yml"):
            self.assertIn(f"{pat} text eol=lf", ga)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.606 windows crlf tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertIn(f'app_version: "{version}"',
                      read("mobile", "app.js"))


if __name__ == "__main__":
    unittest.main()
