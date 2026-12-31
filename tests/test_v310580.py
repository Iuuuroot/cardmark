"""v3.10.580: shortcuts/gestures re-checked, chords
belong to the system everywhere.

Ctrl/Alt/Meta+drag still graded/closed/popped/drew,
cover colour/icon radios swallowed Ctrl/Shift+Arrow
as a pick, and an open sheet swallowed Ctrl+Tab as
focus wrap instead of browser tab switching.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ChordGestures(unittest.TestCase):
    def test_mobile_mirror(self):
        script = """
const m = require("./mobile/app.js");
const base = {isPrimary:true, button:0, buttons:1};
for (const mod of ["ctrlKey","metaKey","altKey"]) {
  if (m.primaryGesturePointer({...base,[mod]:true}))
    throw new Error("chord starts "+mod);
  if (m.gesturePointerHeld({buttons:1,[mod]:true}))
    throw new Error("chord held "+mod);
}
if (!m.primaryGesturePointer(base)) throw new Error("plain");
if (!m.gesturePointerHeld({buttons:1})) throw new Error("held");
if (!m.primaryGesturePointer({...base,shiftKey:true}))
  throw new Error("shift touch/mouse still plain gesture");
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_wiring(self):
        app = read("mobile", "app.js")
        # cover radios: plain key only, IME-safe
        radio = app.split("const radioKeys", 1)[1][:600]
        self.assertIn("imeKey(e) || !plainKeyPress(e)", radio)
        # Tab trap: chords pass through, Shift+Tab traps
        trap = app.split('if (e.key !== "Tab") return;', 1)[1][:400]
        self.assertIn(
            "if (e.ctrlKey || e.metaKey || e.altKey) return;",
            trap)


class VersionConsistency(unittest.TestCase):
    def test_versions_agree(self):
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            f.__version__)
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        app = read("mobile", "app.js")
        self.assertEqual(
            app.count(f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
