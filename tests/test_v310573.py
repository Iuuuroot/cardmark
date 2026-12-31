"""v3.10.573: restore re-checked.

The same deck reads as itself however it was written:
desktop cloze: false / bookkeeping extras renamed the
identical deck on the phone, card order / full-width
name / tag spelling wrote a second file on desktop, and
the restore confirm counts counted junk raw and the
folder/cover shapes restore reads as none.
"""
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


RAW = {
    "decks": [{"name": "D", "cards": [
        {"q": "a", "a": "1"}, {}, None]}, None],
    "stats": {"a": {"right": 1}, "b": None},
    "daily": {"2026-01-01": {"reviewed": 2, "correct": 1},
              "junk": {"reviewed": 9}},
    "settings": {
        "folders": {"f1": {"name": "F", "decks": ["deck-1"]}},
        "deck_covers": [{"id": "deck-1", "color": "sky",
                         "icon": "star"}]},
}


def backup(cards, name="ＭＡＴＨ"):
    return f.parse_backup(json.dumps({
        "kind": "cardmark-backup", "backup_version": 1,
        "stats": {}, "daily": {}, "settings": {},
        "decks": [{"id": "deck-1", "name": name,
                   "cards": cards}]}))


class V310573Restore(unittest.TestCase):
    def test_summary_counts_what_lands(self):
        summary = f.backup_summary(RAW)
        self.assertEqual(
            (summary["decks"], summary["cards"],
             summary["stats"], summary["daily"],
             summary["folders"], summary["covers"],
             summary["has_decks"]),
            (1, 1, 1, 1, 1, 1, True))
        # Map / bare deck shapes restore reads count too.
        bare = f.backup_summary(
            {"decks": {"name": "D",
                       "cards": [{"q": "a", "a": "1"}]}})
        self.assertEqual((bare["decks"], bare["cards"]), (1, 1))

    def test_desktop_same_deck_any_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            with mock.patch.object(app, "app_data_dir",
                                   return_value=root):
                state = app.AppState(
                    stats_file=root / "stats.json")
                state.apply_backup(backup([
                    {"q": "a", "a": "1", "tags": ["Food"]},
                    {"q": "b", "a": "2"}]), "merge")
                self.assertEqual(len(state.cards), 2)
                # Reordered, half-width name, full-width tag:
                # the deck already open, no second file.
                state.apply_backup(backup([
                    {"q": "b", "a": "2"},
                    {"q": "a", "a": "1",
                     "tags": ["ＦＯＯＤ"]}], name="Math"),
                    "merge")
                self.assertEqual(
                    state.last_backup_deck_cards, 0)
                files = list(
                    (root / "decks" / "imported").glob("*.md"))
                self.assertEqual(len(files), 1)
                # Fresh session: the written file loads
                # instead of duplicating.
                fresh = app.AppState(
                    stats_file=root / "stats2.json")
                fresh.apply_backup(backup([
                    {"q": "b", "a": "2"},
                    {"q": "a", "a": "1",
                     "tags": ["food"]}], name="Math"),
                    "merge")
                self.assertEqual(len(fresh.cards), 2)
                self.assertEqual(
                    len(list((root / "decks" / "imported")
                             .glob("*.md"))), 1)
                # A genuinely different deck still lands.
                fresh.apply_backup(backup([
                    {"q": "c", "a": "3"}], name="Other"),
                    "merge")
                self.assertEqual(
                    fresh.last_backup_deck_cards, 1)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const assert = require("node:assert");
const m = require("./mobile/app.js");
// Desktop-written identical deck: cloze: false plus
// bookkeeping extras is the deck already there.
const ex = [{ id: "d1", name: "D", cards: [
  { q: "a", a: "1", tags: ["x"], hint: "h" }] }];
const plan = m.planBackupDeckMerge(["D"],
  [{ id: "d2", name: "D", favorite: true, cards: [
    { q: "a", a: "1", tags: ["x"], hint: "h",
      cloze: false, id: "c9", created: "2026" }] }], ex);
assert.equal(plan.decks.length, 0);
assert.deepEqual(plan.skipped, ["D"]);
assert.deepEqual(plan.favorites, ["d1"]);
// A real cloze difference is a different deck.
const diff = m.planBackupDeckMerge(["D"],
  [{ id: "d3", name: "D", cards: [
    { q: "a", a: "1", tags: ["x"], hint: "h",
      cloze: true }] }], ex);
assert.equal(diff.decks.length, 1);
const summary = m.backupSummary({
  decks: [{ name: "D", cards: [{ q: "a", a: "1" }, {}, null] },
          null],
  stats: { a: { right: 1 }, b: null },
  daily: { "2026-01-01": { reviewed: 2, correct: 1 },
           junk: { reviewed: 9 } },
  settings: { folders: { f1: { name: "F",
                               decks: ["deck-1"] } },
              deck_covers: [{ id: "deck-1", color: "sky",
                              icon: "star" }] } });
assert.deepEqual(
  [summary.decks, summary.cards, summary.stats,
   summary.daily, summary.folders, summary.covers,
   summary.hasDecks],
  [1, 1, 1, 1, 1, 1, true]);
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)
            self.assertNotIn("v3.10.568 —", notes)


if __name__ == "__main__":
    unittest.main()
