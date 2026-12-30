"""v3.10.74: occlusion editor (drag to box a cover)."""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
HTML = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")


class OcclusionEditorTests(unittest.TestCase):
    def test_syntax_round_trips_through_parser(self):
        out = subprocess.run(
            ["node", "-e",
             "const m=require('./mobile/app.js');"
             "console.log(JSON.stringify(["
             "m.occlusionSyntax(10.04,20,30,40,'台北'),"
             "m.occlusionSyntax(-5,0,200,10,''),"
             "m.parseOcclusions(m.occlusionSyntax(10,20,30,40,'x'))"
             "]))"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        syntax, clamped, parsed = json.loads(out.stdout)
        self.assertEqual(syntax, "{{occ:10,20,30,40:台北}}")
        self.assertTrue(clamped.startswith("{{occ:0,0,100,10}}"))
        self.assertEqual(parsed[0]["label"], "x")
        self.assertEqual(parsed[0]["w"], 30)

    def test_editor_wired(self):
        self.assertIn('id="photo-wrap"', HTML)
        self.assertIn("occHint", HTML)
        self.assertIn("pointerdown", APP)
        self.assertIn("touch-action:none", CSS)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
