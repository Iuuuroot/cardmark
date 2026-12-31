"""v3.10.539: import preview re-checked.

The preview says the real count and the sample reads like
a person: bulk .apkg / already-in-decks skip warnings
counted as nothing in the summary (skipped=0, not
truncated, not failed beside the warnings themselves),
a photo-only card previewed as raw ![photo](data:...)
markup, the share tag list silently stopped at 12, and
the phone counted a bulk row as one, the cap as a
skipped card, and a junk preview limit as no samples.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310539ImportPreview(unittest.TestCase):
    def test_bulk_warnings_count(self):
        summary = f.import_summary(
            [f.Card("q", "a")],
            ["5 duplicate note(s) skipped （重複筆記已略過）",
             "3 note(s) with empty question/answer skipped "
             "（題目或答案為空的筆記已略過）",
             "2 image-only card(s) skipped （純圖片卡已略過）",
             "1 image-occlusion note(s) skipped "
             "（圖片遮擋筆記已略過）",
             "4 card(s) already in your decks skipped "
             "（已有相同題目，已略過）"])
        self.assertEqual(summary["duplicates"], 9)
        self.assertEqual(summary["empty"], 3)
        self.assertEqual(summary["other_skipped"], 3)
        self.assertEqual(summary["skipped"], 15)
        self.assertEqual(summary["other_warnings"], 0)
        self.assertIn("15 skipped", summary["headline_en"])
        self.assertIn("純照片", summary["detail_zh"])

    def test_cap_and_unreadable_say_so(self):
        capped = f.import_summary(
            [f.Card("q", "a")],
            ["import capped at 10000 cards （匯入已達上限）"])
        self.assertTrue(capped["truncated"])
        self.assertIn("cap reached", capped["headline_en"])
        self.assertNotIn("0 not imported", capped["headline_en"])
        scanned = f.import_summary(
            [f.Card("q", "a")],
            ["only first 200000 of 300000 notes scanned "
             "（筆記過多，僅掃描前段）"])
        self.assertTrue(scanned["truncated"])
        failed = f.import_summary(
            [], ["cannot read .apkg collection: bad "
                 "（讀不到 .apkg 資料庫）"])
        self.assertTrue(failed["failed"])
        self.assertFalse(failed["ok"])
        # The phone's suppressed spelling counts too.
        suppressed = f.import_summary(
            [f.Card("q", "a")], ["...and 23 more warnings"])
        self.assertEqual(suppressed["suppressed_warnings"], 23)

    def test_bulk_lead_cannot_be_reclassified_by_question(self):
        # A duplicate row whose question reads like a bulk
        # warning is still one duplicate (anchored lead).
        cards, warnings = f.parse_import_text(
            "5 duplicate note(s) skipped,A1\n"
            "5 duplicate note(s) skipped,A2\n")
        summary = f.import_summary(cards, warnings)
        self.assertEqual(summary["duplicates"], 1)
        self.assertEqual(summary["skipped"], 1)

    def test_sample_reads_like_a_person(self):
        photo = ("![photo](data:image/png;base64,"
                 + "A" * 200 + ")")
        self.assertEqual(f.import_preview_sample(photo), "（照片）")
        self.assertEqual(
            f.import_preview_sample("看圖 " + photo), "看圖")
        self.assertEqual(
            f.import_preview_sample("line one\nline two"),
            "line one line two")
        long = f.import_preview_sample("x" * 200)
        self.assertEqual(len(long), 81)
        self.assertTrue(long.endswith("…"))
        pack = f.make_share_pack(
            [f.Card(photo, "ans",
                    tags=[f"t{i}" for i in range(15)])],
            name="x")
        preview = f.share_pack_preview(pack)
        self.assertEqual(preview["samples"], ["（照片）"])
        self.assertEqual(len(preview["tags"]), 12)
        self.assertEqual(preview["tag_count"], 15)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const assert = require("assert");
assert.deepStrictEqual(m.summarizeImportWarnings([
  "5 duplicate note(s) skipped",
  "3 note(s) with empty question/answer skipped",
  "2 image-only card(s) skipped",
  "4 card(s) already in your decks skipped",
  "truncated: kept first 10000 cards",
  "...and 23 more warnings",
  "separator must not be empty"]),
  { total: 37, duplicates: 9, blanks: 3, other: 25 });
assert.strictEqual(
  m.previewSample("![photo](data:image/png;base64," +
    "A".repeat(200) + ")"), "（照片）");
assert.strictEqual(
  m.previewSample("a\\nb"), "a b");
// Emoji at the clip stays whole.
const clipped = m.previewSample("x".repeat(79) + "\\u{1F600}y");
assert.ok(clipped.endsWith("\\u{1F600}…"));
// Junk limit heals to five like desktop, full-width counts.
const text = Array.from({length: 9},
  (_, i) => `t${i}\\td${i}`).join("\\n");
assert.strictEqual(m.quizletPreview(text, "tab", "newline",
  [], NaN).cards.length, 5);
assert.strictEqual(m.quizletPreview(text, "tab", "newline",
  [], true).cards.length, 5);
assert.strictEqual(m.quizletPreview(text, "tab", "newline",
  [], "２").cards.length, 2);
assert.strictEqual(m.quizletPreview(text, "tab", "newline",
  [], -1).cards.length, 0);
const pack = m.makeSharePack(
  [{ q: "![p](x.jpg)", a: "b",
     tags: Array.from({length: 15}, (_, i) => "t" + i) }], "x");
const preview = m.sharePackPreview(pack);
assert.deepStrictEqual(preview.samples, ["（照片）"]);
assert.strictEqual(preview.tags.length, 12);
assert.strictEqual(preview.tagCount, 15);
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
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
