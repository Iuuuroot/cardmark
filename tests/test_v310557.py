"""v3.10.557: backup re-checked, the backup carries
nothing else and reads the way it was written.

A Gemini key nested in a stats record / settings
sub-object rode through parse/make/merge, web-copy
separators stayed raw (desktop) or healed to � (phone)
in backup cards and stats faces, folder-map / cover-list
shapes counted as none and dropped on the phone, and
active_deck "1" / 第2副 restored on deck 0.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


BACKUP = {
    "kind": "cardmark-backup", "backup_version": 1,
    "stats": {"k": {"question": "Q\u2028x\u000by\u202ez",
                    "answer": "A\u0085B", "right": 1,
                    "gemini_api_key": "SECRET1",
                    "nested": {"api_key": "SECRET2"}}},
    "daily": {"2026-12-31": {"reviewed": 1, "correct": 1,
                             "api_key": "SECRET9"}},
    "settings": {"gemini": {"api_key": "SECRET3"},
                 "folders": {"f1": {"name": "F",
                                    "decks": ["d1"]}},
                 "deck_covers": [{"id": "d1",
                                  "color": "sky",
                                  "icon": "star"}]},
    "decks": [{"name": "D", "id": "d1", "cards": [
        {"q": "Q\u2028x\u000by", "a": "A\u0085B",
         "hint": "H\u2029I",
         "gemini_api_key": "SECRET6"}]},
        {"name": "E", "id": "d2",
         "cards": [{"q": "q2", "a": "a2"}]}],
    "active_deck": "第2副",
}


class BackupRecheckTest(unittest.TestCase):
    def test_nested_secret_never_rides(self):
        parsed = f.parse_backup(BACKUP)
        self.assertNotIn("SECRET", json.dumps(parsed))
        made = f.make_backup(
            parsed["stats"], parsed["daily"],
            parsed["settings"], decks=parsed["decks"])
        self.assertNotIn("SECRET", json.dumps(made))
        merged = f.merge_backup({}, {}, BACKUP)
        self.assertNotIn("SECRET", json.dumps(merged))

    def test_separators_break_and_marks_heal(self):
        parsed = f.parse_backup(BACKUP)
        card = parsed["decks"][0]["cards"][0]
        self.assertEqual(card["q"], "Q\nx\ny")
        self.assertEqual(card["a"], "A\nB")
        self.assertEqual(card["hint"], "H\nI")
        self.assertEqual(parsed["stats"]["k"]["question"],
                         "Q\nx\ny\ufffdz")
        self.assertEqual(parsed["stats"]["k"]["answer"],
                         "A\nB")

    def test_folder_cover_shapes_count_and_land(self):
        parsed = f.parse_backup(BACKUP)
        self.assertEqual(len(parsed["settings"]["folders"]), 1)
        self.assertEqual(
            parsed["settings"]["deck_covers"]["d1"]["color"],
            "sky")
        summary = f.backup_summary(parsed)
        self.assertEqual(summary["folders"], 1)
        self.assertEqual(summary["covers"], 1)
        self.assertEqual(parsed["dropped"]["folders"], 0)
        self.assertEqual(parsed["dropped"]["covers"], 0)

    def test_active_deck_plain_spelling(self):
        self.assertEqual(
            f.parse_backup(BACKUP)["active_deck"], 1)
        self.assertEqual(f.parse_backup(
            {**BACKUP, "active_deck": "1"})["active_deck"], 1)
        self.assertEqual(f.parse_backup(
            {**BACKUP, "active_deck": "junk"})["active_deck"], 0)
        self.assertEqual(f.parse_backup(
            {**BACKUP, "active_deck": 99})["active_deck"], 1)

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.557 backup tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const b = { kind: "cardmark-backup",
  settings: { folders: { f1: { name: "F", decks: ["d1"] } },
    deck_covers: [{ id: "d1", color: "sky", icon: "star" }] },
  decks: [{ name: "D", id: "d1",
            cards: [{ q: "Q\\u2028x", a: "a" }] },
          { name: "E", id: "d2",
            cards: [{ q: "q2", a: "a2" }] }],
  active_deck: "第2副" };
const p = m.parseBackup(b);
console.log(JSON.stringify({
  q: p.decks[0].cards[0].q,
  folders: p.settings.folders.length,
  cover: p.settings.deck_covers.d1.color,
  active: p.active_deck }));
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(got, {
            "q": "Q\nx", "folders": 1,
            "cover": "sky", "active": 1})

    def test_version_consistent(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "mobile/app.js",
                    "CHANGELOG.md",
                    ".github/workflows/build-apk.yml",
                    ".github/workflows/build-exe.yml"):
            self.assertIn(f.__version__, read(rel), rel)
        for rel in (".github/workflows/build-apk.yml",
                    ".github/workflows/build-exe.yml"):
            notes = read(rel)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)
            self.assertNotIn("v3.10.553 —", notes)


if __name__ == "__main__":
    unittest.main()
