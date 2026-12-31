"""Drag-and-drop re-checked, one sheet at a time and
nothing vanishes quietly.

A photo, a backup and a share pack dropped together
opened all three sheets stacked (the note even said one
at a time), and confirming the backup replaced the decks
under the open photo editor.  A folder some browsers
hand over with no File at all vanished silently, handing
files to the import input failing outright was a silent
skip, and a photo named .avif/.bmp/.svg, a deck name with
a look-alike trailing space, or an extension-less
Markdown/PDF routed nowhere as "unsupported".
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DragDrop524(unittest.TestCase):
    def test_mobile_mirror_via_node(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("assert");
// Photo extensions the picker (image/*) already takes.
for (const ext of ["avif", "bmp", "heif", "jfif", "svg",
                   "tif", "tiff"])
  assert.equal(m.dropRoute("photo." + ext, ""),
               "album-file", ext);
// Look-alike trailing space / one-dot leader / markdown
// spellings are the same name.
assert.equal(m.dropRoute("deck.md\\u00a0", ""),
             "import-file");
assert.equal(m.dropRoute("deck.md\\u3000", ""),
             "import-file");
assert.equal(m.dropRoute("deck\\u2024md", ""),
             "import-file");
assert.equal(m.dropRoute("deck.mdown", ""), "import-file");
assert.equal(m.dropRoute("backup.json\\u00a0", ""),
             "backup-file");
// Extension-less Markdown/PDF route by the carried type;
// genuinely unsupported kinds still refuse.
assert.equal(m.dropRoute("deck", "text/x-markdown"),
             "import-file");
assert.equal(m.dropRoute("notes", "application/pdf"),
             "import-csv-file");
assert.equal(m.dropRoute("song.mp3", "audio/mpeg"), null);
assert.equal(m.dropRoute("deck.exe", ""), null);
// One interactive sheet at a time, total: deck files all
// import, the first photo/backup/share runs, the rest
// are reported skipped instead of stacking sheets.
const plan = m.planDrop([
  { name: "a.md" }, { name: "one.png" },
  { name: "bak.json" }, { name: "pack.cardmark.json" },
  { name: "b.csv" }, { name: "c.csv" },
]);
const grouped = Object.fromEntries(plan.groups.map(
  ([route, files]) => [route, files.map((x) => x.name)]));
assert.deepEqual(grouped["import-file"], ["a.md"]);
assert.deepEqual(grouped["album-file"], ["one.png"]);
assert.deepEqual(grouped["import-csv-file"],
                 ["b.csv", "c.csv"]);
assert.deepEqual(plan.skipped,
                 ["bak.json", "pack.cardmark.json"]);
// Whichever interactive file is first is the one that runs.
const plan2 = m.planDrop([
  { name: "bak.json" }, { name: "one.png" }]);
assert.deepEqual(plan2.groups.map(([r]) => r),
                 ["backup-file"]);
assert.deepEqual(plan2.skipped, ["one.png"]);
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_drop_wiring_no_silent_vanish(self):
        js = read("mobile", "app.js")
        # Dispatch failure is reported in plain words, both
        # languages, not a silent continue.
        self.assertIn('t("dropFailed"', js)
        self.assertIn("dispatchFailed += routed.length", js)
        self.assertIn("dropFailed:", js)
        # A folder handed over with no File counts as a
        # folder so the note names it.
        self.assertIn("isDirectory: true, file: null", js)
        # The delayed note waits only when something
        # actually dispatched.
        self.assertIn("if (dispatched) setTimeout", js)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
