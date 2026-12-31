"""v3.10.543: backup re-checked.

The backup written the way it reads is the same backup:
類型: 備份 / 版本: v1, 牌組 / 學習進度 / 每日紀錄 / 設定,
decks as a {key: deck} map or one bare deck, and
stats/daily/settings as a list were rejected as not a
backup / damaged or restored with settings gone; a junk
canonical field blocked a good twin beside it, and the
maker read those shapes as an empty backup.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


DECK = {"id": "d1", "name": "Deck",
        "cards": [{"q": "apple", "a": "蘋果"}]}


class V310543Backup(unittest.TestCase):
    def test_alias_fields_and_shapes(self):
        parsed = f.parse_backup({
            "類型": "備份", "版本": "v1", "牌組": [DECK],
            "學習進度": {"x": {"right": 2}},
            "每日紀錄": {"2026-12-31":
                         {"reviewed": 3, "correct": 2}},
            "設定": [{"theme": "night"}]})
        self.assertEqual(len(parsed["decks"]), 1)
        self.assertEqual(
            parsed["decks"][0]["cards"][0]["q"], "apple")
        self.assertEqual(parsed["stats"]["x"]["right"], 2)
        self.assertEqual(
            parsed["daily"]["2026-12-31"]["reviewed"], 3)
        self.assertEqual(
            parsed["settings"]["theme"], "night")
        self.assertTrue(parsed["stats_present"])
        self.assertTrue(parsed["decks_present"])

    def test_junk_canonical_falls_through(self):
        parsed = f.parse_backup({
            "kind": "junk", "類型": "備份",
            "backup_version": "junk", "版本": "第1版",
            "decks": "junk", "牌組": {"d1": DECK},
            "stats": "junk",
            "進度": [{"id": "x", "right": 1}],
            "daily": [{"日期": "2026-12-31",
                       "reviewed": 1, "correct": 1}]})
        self.assertEqual(parsed["decks"][0]["id"], "d1")
        self.assertEqual(parsed["stats"]["x"]["right"], 1)
        self.assertIn("2026-12-31", parsed["daily"])

    def test_kind_and_version_spellings(self):
        for mut in ({"kind": "backup",
                     "backup_version": "1.0"},
                    {"kind": "CardMark 備份",
                     "backup_version": "１"},
                    {"type": "backup", "version": 1}):
            parsed = f.parse_backup(
                {**mut, "decks": DECK})
            self.assertEqual(len(parsed["decks"]), 1, mut)
        # A share pack is still not a backup; a newer
        # version under any spelling still says update;
        # junk stats with no good twin still rejects.
        with self.assertRaises(ValueError):
            f.parse_backup({"kind": "cardmark-share",
                            "backup_version": 1,
                            "decks": [DECK]})
        with self.assertRaises(ValueError) as ctx:
            f.parse_backup({"類型": "備份", "版本": 2,
                            "牌組": [DECK]})
        self.assertIn("newer", str(ctx.exception))
        with self.assertRaises(ValueError):
            f.parse_backup({"kind": f.BACKUP_KIND,
                            "backup_version": 1,
                            "stats": "junk",
                            "decks": [DECK]})

    def test_maker_shapes(self):
        made = f.make_backup(
            [{"id": "x", "right": 2}],
            [{"date": "2026-12-31", "reviewed": 1,
              "correct": 1}],
            [{"theme": "night",
              "gemini_api_key": "SECRET"}],
            decks={"d1": DECK})
        self.assertEqual(made["stats"]["x"]["right"], 2)
        self.assertEqual(
            made["daily"]["2026-12-31"]["reviewed"], 1)
        self.assertEqual(
            made["settings"]["theme"], "night")
        self.assertNotIn("gemini_api_key",
                         made["settings"])
        self.assertEqual(made["decks"][0]["id"], "d1")
        bare = f.make_backup({}, decks=DECK)
        self.assertEqual(len(bare["decks"]), 1)

    def test_canonical_still_wins(self):
        parsed = f.parse_backup({
            "kind": f.BACKUP_KIND, "類型": "分享包",
            "backup_version": 1, "版本": 2,
            "decks": [DECK], "牌組": [],
            "stats": {"x": {"right": 3}},
            "學習進度": {"y": {"right": 9}}})
        self.assertEqual(list(parsed["stats"]), ["x"])
        self.assertEqual(len(parsed["decks"]), 1)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const assert = require("node:assert");
const m = require("./mobile/app.js");
const deck = { id: "d1", name: "Deck",
  cards: [{ q: "apple", a: "蘋果" }] };
const parsed = m.parseBackup({
  "類型": "備份", "版本": "v1", "牌組": [deck],
  "學習進度": { x: { right: 2 } },
  "每日紀錄": { "2026-12-31":
    { reviewed: 3, correct: 2 } },
  "設定": [{ theme: "night" }] });
assert.equal(parsed.decks.length, 1);
assert.equal(parsed.stats.x.right, 2);
assert.equal(parsed.settings.theme, "night");
const twin = m.parseBackup({
  kind: "junk", "類型": "備份",
  backup_version: "junk", "版本": "第1版",
  decks: "junk", "牌組": { d1: deck },
  stats: "junk", "進度": [{ id: "x", right: 1 }] });
assert.equal(twin.decks[0].id, "d1");
assert.equal(twin.stats.x.right, 1);
assert.equal(m.parseBackup({
  kind: "cardmark backup", backup_version: "1.0",
  decks: deck }).decks.length, 1);
assert.throws(() => m.parseBackup({
  kind: "cardmark-share", backup_version: 1,
  decks: [deck] }), /not a CardMark backup/);
assert.throws(() => m.parseBackup({
  "類型": "備份", "版本": 2, "牌組": [deck] }),
  /newer CardMark/);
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
