"""v3.10.558: restore merge re-checked.

Merging the same backup lands once: a current record
under a legacy key merged as two records for one card,
the same deck with cards/tags reordered renamed into a
second copy, a skipped duplicate dropped its star, and
plain-word restore choices raised unknown mode.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310558RestoreMerge(unittest.TestCase):
    def test_current_record_rekeys_to_same_card(self):
        stats, _daily, _settings = f.merge_backup(
            {"k": {"right": 5, "question": "q",
                   "answer": "a"}}, {},
            {"stats": {"x": {"right": 1, "wrong": 9,
                             "question": "q", "answer": "a",
                             "favorite": True}}},
            mode="merge")
        self.assertEqual(len(stats), 1)
        only = next(iter(stats.values()))
        self.assertEqual(only["right"] + only["wrong"], 10)
        self.assertTrue(only["favorite"])
        # Overwrite keeping current (no stats in backup)
        # re-keys the same way, no split record left.
        stats, _d, _s = f.merge_backup(
            {"k": {"right": 5, "question": "q",
                   "answer": "a"},
             "k2": {"right": 2, "question": "q",
                    "answer": "a"}}, {},
            {"decks": [{"name": "D", "cards": []}]},
            mode="overwrite")
        self.assertEqual(len(stats), 1)

    def test_plain_word_modes_count(self):
        for mode in ("restore merge", "Merge（合併）",
                     "合併（merge）", "keep both", "保留兩邊",
                     "兩邊都保留"):
            self.assertEqual(f.clean_restore_mode(mode),
                             "merge", mode)
        for mode in ("restore overwrite", "覆蓋（overwrite）",
                     "replace", "取代", "全部取代"):
            self.assertEqual(f.clean_restore_mode(mode),
                             "overwrite", mode)
        self.assertIsNone(f.clean_restore_mode("junk"))
        with self.assertRaises(ValueError):
            f.merge_backup({}, {}, {}, mode="junk")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const assert = require("node:assert");
const m = require("./mobile/app.js");
const cur = { stats: { k: { right: 5, question: "q",
                            answer: "a" } }, daily: {} };
const merged = m.mergeBackupData(cur,
  { stats: { x: { right: 1, wrong: 9, question: "q",
                  answer: "a", favorite: true } },
    daily: {} }, "保留兩邊");
assert.equal(Object.keys(merged.stats).length, 1);
assert.equal(m.cleanRestoreMode("Merge（合併）"), "merge");
assert.equal(m.cleanRestoreMode("取代"), "overwrite");
assert.equal(m.cleanRestoreMode("junk"), null);
const ex = [{ id: "d1", name: "D", cards: [
  { q: "a", a: "1", tags: ["x", "y"] },
  { q: "b", a: "2" }] }];
const plan = m.planBackupDeckMerge(["D"],
  [{ id: "d2", name: "D", favorite: true, cards: [
    { q: "b", a: "2" },
    { q: "a", a: "1", tags: ["y", "x"] }] }], ex);
assert.equal(plan.decks.length, 0);
assert.deepEqual(plan.skipped, ["D"]);
assert.deepEqual(plan.favorites, ["d1"]);
// A genuinely different deck still renames and keeps.
const diff = m.planBackupDeckMerge(["D"],
  [{ id: "d3", name: "D", cards: [{ q: "c", a: "3" }] }],
  ex);
assert.equal(diff.decks[0].name, "D (2)");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_caller_applies_favorite_star(self):
        app = read("mobile", "app.js")
        self.assertIn("plan.favorites", app)
        self.assertIn("kept.favorite = true", app)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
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
            self.assertNotIn("v3.10.553 —", notes)


if __name__ == "__main__":
    unittest.main()
