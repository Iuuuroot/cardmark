"""v3.10.611: Windows EXE build — file URL pathname.

The v606 Build Windows EXE run failed 3 of 3605 unit tests,
all test_mobile_mirror, at the precache check in
tests/test_mobile.mjs: "precache entry missing on disk:
index.html". The test built its on-disk path from
``new URL(import.meta.url)`` plus ``.pathname``, which on
Windows is "/C:/..." — path.join drops the drive letter and
points at a folder that does not exist, although index.html
was right there. Every on-disk lookup in the mobile test now
goes through fileURLToPath, which strips the leading slash
and decodes percent-escaped characters.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
BAD = "new URL(import.meta.url)" + ".pathname"


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class WindowsPathTest(unittest.TestCase):
    def test_no_url_pathname_lookups(self):
        js = read("tests", "test_mobile.mjs")
        self.assertNotIn(BAD, js)
        self.assertIn(
            'import { fileURLToPath } from "node:url";', js)
        # The 8 former pathname sites (precache, perf guards,
        # polish, two shell checks, ...) plus the v611 segment.
        self.assertGreaterEqual(
            js.count("fileURLToPath(import.meta.url)"), 8)

    def test_precache_entries_exist_on_disk(self):
        # Mirror the failing check itself, in Node, the same
        # way test_mobile.mjs now resolves the mobile folder.
        script = (
            "const fs=require('node:fs');"
            "const path=require('node:path');"
            "const {fileURLToPath}=require('node:url');"
            "const m=require('./mobile/app.js');"
            "const dir=path.join(path.dirname("
            "fileURLToPath('file://'+process.cwd()"
            "+'/tests/test_mobile.mjs')),'..','mobile');"
            "const missing=m.OFFLINE_SHELL.filter("
            "e=>e!=='./'&&!fs.existsSync(path.join(dir,e)));"
            "console.log(JSON.stringify(missing));"
            "process.exit(missing.length?1:0);")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0,
                         out.stdout + out.stderr)
        self.assertEqual(out.stdout.strip(), "[]")

    def test_windows_drive_pathname_would_break(self):
        # Pin the root cause with win32 path semantics: the
        # pathname form loses the drive, fileURLToPath's
        # result (no leading slash) keeps it.
        script = (
            "const path=require('node:path').win32;"
            "const bad=path.join(path.dirname("
            "'/C:/repo/tests/test_mobile.mjs'),'..','mobile',"
            "'index.html');"
            "const good=path.join(path.dirname("
            "'C:\\\\repo\\\\tests\\\\test_mobile.mjs'),'..',"
            "'mobile','index.html');"
            "console.log(JSON.stringify([bad,good]));")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=120,
            check=True)
        self.assertIn(r'"\\C:\\repo\\mobile\\index.html"',
                      out.stdout)
        self.assertIn(r'"C:\\repo\\mobile\\index.html"',
                      out.stdout)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.611 windows path tests OK",
            out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.606 —", notes)


if __name__ == "__main__":
    unittest.main()
