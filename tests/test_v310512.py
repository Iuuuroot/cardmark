"""On-device photo cards: made ready, no blank typing.

Real-device screenshot: local making still asked the user
to type the answer.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class LocalPhotoCards(unittest.TestCase):
    def test_mobile_local_makes_cards(self):
        self.assertIn("function localPhotoCards(", JS)
        self.assertIn("TextDetector", JS)
        self.assertNotIn("contentBands(rowDark)", JS)  # v587
        handler = JS[JS.index('$("photo-local")'):
                     JS.index('$("photo-auto")')]
        self.assertIn("localPhotoCards(\"\", blocks, []",
                      handler)  # v642 preview first
        self.assertIn("start(cards[0])", JS)  # v642 after preview confirm
        self.assertIn("確認後建立並測驗", JS)
        # Blank typed side filled by the photo itself.
        self.assertIn("if (!a && frontPhoto)", JS)
        self.assertIn(
            "mobile v3.10.512 local photo tests OK",
            (ROOT / "tests/test_mobile.mjs").read_text())

    def test_local_cards_node(self):
        script = """
const m = require("./mobile/app.js");
const ocr = m.localPhotoCards("data:x",
  [{text:"apple 蘋果",x:10,y:20,w:30,h:10},
   {text:"apple 蘋果",x:0,y:0,w:10,h:10}], [], {});
if (ocr.length !== 1 || ocr[0].q !== "apple" ||
    ocr[0].a !== "蘋果" || ocr[0].q.includes("data:x"))
  throw new Error("ocr");
const bands = m.localPhotoCards("data:x", [],
  [{y:10,h:20,crop:"data:crop"}], {q:"", a:""});
if (bands.length !== 0) throw new Error("band");  // v587
const bare = m.localPhotoCards("data:x", [], [], {});
if (bare.length !== 0) throw new Error("bare");  // v587
const typed = m.localPhotoCards("data:x", [], [],
  {q:"Q", a:"意思"});
if (typed[0].a !== "意思") throw new Error("typed");
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_desktop_local_makes_cards(self):
        self.assertIn("def _local_photo_cards(self,", APP)
        self.assertIn("command=self._local_photo_cards", APP)
        self.assertIn('entries["photo_answer"].insert(', APP)
        self.assertIn("確認後建立並測驗", APP)

    def test_version_consistent(self):
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text()
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)


if __name__ == "__main__":
    unittest.main()
