"""v3.10.493: Drag-and-drop re-checked, every dropped
file counts.

Dropping several csv/tsv files imported only the first
(the handler read files[0]) and silently threw the rest
away; a second photo/backup/share pack in the same drop
vanished the same way.  A full-width file name routed
nowhere, a dropped folder failed as a damaged deck, a
dragged link navigated the browser away from the app,
and the drop overlay could stick when the node under
the cursor re-rendered mid-drag.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310493DragDrop(unittest.TestCase):
    def test_mobile_mirror_via_node(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("assert");
assert.equal(m.dropRoute("deck．ＭＤ"), "import-file");
assert.equal(m.dropRoute("deck。csv"), "import-csv-file");
assert.equal(m.dropRoute("deck.md "), "import-file");
assert.equal(m.dropRoute("deck.csv."), "import-csv-file");
assert.equal(m.dropRoute("deck\\u200b.txt"), "import-file");
assert.equal(m.dropRoute("deck", "text/csv"),
             "import-csv-file");
assert.equal(m.dropRoute("deck.exe",
             "application/x-msdownload"), null);
const plan = m.planDrop([
  { name: "a.csv" }, { name: "b.csv" },
  { name: "one.png" }, { name: "two.png" },
  { name: "decks", isDirectory: true },
  { name: "song.mp3", type: "audio/mpeg" },
]);
const grouped = Object.fromEntries(plan.groups.map(
  ([route, files]) => [route, files.map((x) => x.name)]));
assert.deepEqual(grouped["import-csv-file"],
                 ["a.csv", "b.csv"]);
assert.deepEqual(grouped["album-file"], ["one.png"]);
assert.deepEqual(plan.skipped, ["two.png"]);
assert.deepEqual(plan.folders, ["decks"]);
assert.deepEqual(plan.unknown, ["song.mp3"]);
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_drop_wiring(self):
        js = read("mobile", "app.js")
        # Multi-file csv import + honest skipped/folder/link
        # notes + overlay ends when the drag leaves the
        # window.
        self.assertIn("files.length > 1", js)
        self.assertIn('t("dropOnlyFirst"', js)
        self.assertIn('t("dropFolder"', js)
        self.assertIn('t("dropNotFile")', js)
        self.assertIn("webkitGetAsEntry", js)
        self.assertIn("if (!e.relatedTarget)", js)
        self.assertIn('addEventListener("dragend"', js)
        html = read("mobile", "index.html")
        self.assertIn(
            'id="import-csv-file" type="file" '
            'accept=".csv,.tsv,.txt,text/csv" multiple', html)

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
