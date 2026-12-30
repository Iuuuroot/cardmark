"""v3.10.384 Gemini full-auto photo cards."""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


class T(unittest.TestCase):
    def test_parse_and_quota(self):
        script = """
const m = require("./mobile/app.js");
const cards = m.parseGeminiCards(JSON.stringify([
  {q:"蘋果英文?", a:"apple 蘋果", hint:"水果", tags:["#Food"],
   occ:{x:10,y:20,w:30,h:10}},
  {q:"", a:"", occ:null},
  {q:"x", a:"y", occ:{x:90,y:90,w:50,h:50}},
]));
console.log(JSON.stringify({
  cards, quota: m.geminiErrorKind(429, ""),
  quota2: m.geminiErrorKind(400, "RESOURCE_EXHAUSTED"),
  auth: m.geminiErrorKind(403, ""), other: m.geminiErrorKind(500, ""),
  themes: m.THEMES.length,
}));
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(len(data["cards"]), 2)
        self.assertEqual(data["cards"][0]["a"], "apple 蘋果")
        self.assertEqual(data["cards"][0]["tags"], ["food"])
        self.assertEqual(data["cards"][1]["occ"], {"x":90,"y":90,"w":10,"h":10})  # clamped v370
        self.assertEqual(data["quota"], "quota")
        self.assertEqual(data["quota2"], "quota")
        self.assertEqual(data["auth"], "auth")
        self.assertEqual(data["themes"], 24)

    def test_key_never_in_backup(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("cardmark.gemini.key.v1", js)
        self.assertIn("generativelanguage.googleapis.com", js)
        backup = js[js.index("function makeBackup"):
                    js.index("function makeBackup") + 3000]
        self.assertNotIn("gemini", backup.lower())

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
