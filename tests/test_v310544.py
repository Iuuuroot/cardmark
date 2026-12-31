"""v3.10.544: restore merge re-checked.

The choice written the way the buttons read is the same
choice: 合併 / 覆蓋 / Merge raised "unknown restore mode",
and a backup in the alias fields / list / map shapes parse
already reads merged with progress, daily, settings and
decks left behind (or blocked as empty on overwrite).
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


ALIAS = {
    "學習進度": [{"id": "x", "right": 5}],
    "每日紀錄": [{"date": "2026-12-31",
                  "reviewed": 3, "correct": 2}],
    "設定": [{"theme": "night",
              "folders": {"f1": {"name": "F",
                                 "decks": ["d1"]}},
              "deck_covers": [{"id": "d1",
                               "color": "sky",
                               "icon": "star"}]}],
    "牌組": {"d1": {"name": "D", "cards": []}},
}


class V310544RestoreMerge(unittest.TestCase):
    def test_mode_written_as_buttons_read(self):
        for mode in ("merge", "Merge", " 合併 ", "ＭＥＲＧＥ",
                     "合併還原", {"mode": "合併"}, ["merge"]):
            stats, _daily, _settings = f.merge_backup(
                {"x": {"right": 1}}, {},
                {"stats": {"x": {"right": 5}}}, mode=mode)
            self.assertEqual(stats["x"]["right"], 5, mode)
        for mode in ("overwrite", "Overwrite", "覆蓋",
                     "覆蓋還原", "還原覆蓋"):
            stats, _daily, _settings = f.merge_backup(
                {"x": {"right": 1}, "y": {"right": 9}}, {},
                {"stats": {"x": {"right": 5}}}, mode=mode)
            self.assertNotIn("y", stats, mode)
        self.assertEqual(f.clean_restore_mode("junk"), None)
        with self.assertRaises(ValueError):
            f.merge_backup({}, {}, {}, mode="junk")

    def test_alias_backup_merges_whole(self):
        stats, daily, settings = f.merge_backup(
            {"x": {"right": 1}}, {}, ALIAS, mode="合併")
        self.assertEqual(stats["x"]["right"], 5)
        self.assertEqual(daily["2026-12-31"]["reviewed"], 3)
        self.assertEqual(settings["theme"], "night")
        self.assertEqual(settings["folders"][0]["id"], "f1")
        self.assertEqual(
            settings["deck_covers"]["d1"]["color"], "sky")

    def test_alias_backup_overwrites_not_empty(self):
        stats, daily, _settings = f.merge_backup(
            {"x": {"right": 1}}, {}, ALIAS, mode="覆蓋")
        self.assertEqual(stats["x"]["right"], 5)
        self.assertIn("2026-12-31", daily)
        # A truly empty backup still cannot overwrite.
        with self.assertRaises(ValueError):
            f.merge_backup({"x": {"right": 1}}, {}, {},
                           mode="覆蓋")

    def test_current_list_shapes_survive_merge(self):
        stats, daily, _settings = f.merge_backup(
            [{"id": "x", "right": 9}],
            [{"date": "2026-12-30", "reviewed": 2,
              "correct": 1}],
            {"stats": {}, "daily": {}})
        self.assertEqual(stats["x"]["right"], 9)
        self.assertEqual(daily["2026-12-30"]["reviewed"], 2)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const assert = require("node:assert");
const m = require("./mobile/app.js");
const cur = { stats: { x: { right: 1 } }, daily: {} };
for (const mode of ["Merge", "合併", "ＭＥＲＧＥ",
                    { mode: "合併" }, ["merge"]]) {
  assert.equal(m.mergeBackupData(
    cur, { stats: { x: { right: 5 } } }, mode)
    .stats.x.right, 5, JSON.stringify(mode));
}
const alias = {
  "學習進度": [{ id: "x", right: 5 }],
  "每日紀錄": [{ date: "2026-12-31",
                 reviewed: 3, correct: 2 }],
  "設定": [{ theme: "night",
             folders: { f1: { name: "F",
                              decks: ["d1"] } },
             deck_covers: [{ id: "d1", color: "sky",
                             icon: "star" }] }],
  "牌組": { d1: { name: "D",
                  cards: [{ q: "a", a: "b" }] } } };
const merged = m.mergeBackupData(cur, alias, "合併");
assert.equal(merged.stats.x.right, 5);
assert.equal(merged.daily["2026-12-31"].reviewed, 3);
assert.equal(merged.settings.theme, "night");
assert.equal(merged.settings.folders[0].id, "f1");
assert.equal(
  merged.settings.deck_covers.d1.color, "sky");
assert.equal(merged.decks.length, 1);
assert.equal(merged.decks[0].id, "d1");
assert.equal(m.mergeBackupData(cur, alias, "覆蓋")
  .stats.x.right, 5);
assert.throws(() => m.mergeBackupData(
  cur, {}, "覆蓋"), /empty/);
assert.throws(() => m.mergeBackupData(
  cur, {}, "junk"), /unknown restore mode/);
const kept = m.mergeBackupData(
  { stats: [{ id: "x", right: 9 }],
    daily: [{ date: "2026-12-30",
              reviewed: 2, correct: 1 }] },
  { stats: {}, daily: {} });
assert.equal(kept.stats.x.right, 9);
assert.equal(kept.daily["2026-12-30"].reviewed, 2);
const plan = m.planBackupDeckMerge(
  "D", { d1: { name: "D", cards: [] } }, []);
assert.equal(plan.decks[0].name, "D (2)");
const bare = m.planBackupDeckMerge(
  [], { name: "E", cards: [] },
  { d0: { name: "D", cards: [] } });
assert.equal(bare.decks[0].name, "E");
const union = m.mergeFoldersCovers(
  [], {}, { f1: { name: "F", decks: ["d1"] } },
  [{ id: "d1", color: "sky", icon: "star" }]);
assert.equal(union.folders[0].id, "f1");
assert.equal(union.covers.d1.color, "sky");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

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


if __name__ == "__main__":
    unittest.main()
