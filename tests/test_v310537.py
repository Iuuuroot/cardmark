"""v3.10.537: card editing re-checked.

The side written the way the edit form reads is the
same side: 題目/答案, 問題, front/back / 正面/背面
restored with the whole card gone, and a side stored
as lines or {text: ...} dropped the same way.
Any spelling counts now, phone and desktop.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310537CardEditing(unittest.TestCase):
    def test_alias_keys_count(self):
        decks = f._clean_backup_decks([{"name": "d", "cards": [
            {"題目": "apple", "答案": "蘋果"},
            {"問題": "cat", "back": "貓"},
            {"front": "dog", "背面": "狗"},
            {"正面": "bird", "a": "鳥"},
        ]}])
        self.assertEqual(
            [(c["q"], c["a"]) for c in decks[0]["cards"]],
            [("apple", "蘋果"), ("cat", "貓"),
             ("dog", "狗"), ("bird", "鳥")])
        fields = f._share_card_fields(
            {"題目": "apple", "答案": "蘋果"})
        self.assertEqual(fields["question"], "apple")
        self.assertEqual(fields["answer"], "蘋果")

    def test_side_shapes_count(self):
        decks = f._clean_backup_decks([{"name": "d", "cards": [
            {"q": ["line1", "line2"], "a": {"text": "ans"}},
            {"q": {"題目": "qq"}, "a": ["a1", "a2"]},
            {"q": {"junk": "x"}, "a": "a"},
        ]}])
        cards = decks[0]["cards"]
        self.assertEqual(cards[0]["q"], "line1\nline2")
        self.assertEqual(cards[0]["a"], "ans")
        self.assertEqual(cards[1]["q"], "qq")
        self.assertEqual(cards[1]["a"], "a1\na2")
        # Junk shape still counts as junk: no question.
        self.assertEqual(cards[2]["q"], "")

    def test_junk_canonical_does_not_block_twin(self):
        decks = f._clean_backup_decks([{"name": "d", "cards": [
            {"q": "", "題目": "bird", "a": [], "答案": "鳥"},
            {"q": "keep", "題目": "drop",
             "a": "keep-a", "答案": "drop-a"},
        ]}])
        cards = decks[0]["cards"]
        self.assertEqual((cards[0]["q"], cards[0]["a"]),
                         ("bird", "鳥"))
        self.assertEqual((cards[1]["q"], cards[1]["a"]),
                         ("keep", "keep-a"))

    def test_share_and_gemini_rows(self):
        pack = f.make_share_pack(
            [{"正面": "dog", "背面": "狗"}])
        self.assertEqual(pack["card_count"], 1)
        self.assertEqual(pack["cards"][0]["question"], "dog")
        rows = app.parse_gemini_cards(json.dumps(
            [{"題目": "apple", "答案": "蘋果"}]))
        self.assertEqual(rows[0]["q"], "apple")
        self.assertEqual(rows[0]["a"], "蘋果")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const c1 = m.cleanCard({"題目": "apple", "答案": "蘋果"});
if (c1.q !== "apple" || c1.a !== "蘋果" ||
    "題目" in c1 || "答案" in c1)
  throw new Error("alias " + JSON.stringify(c1));
const c2 = m.cleanCard(
  {front: ["c", "at"], back: {text: "貓"}});
if (c2.q !== "c\\nat" || c2.a !== "貓" || "front" in c2)
  throw new Error("shape " + JSON.stringify(c2));
const c3 = m.cleanCard(
  {q: "", "問題": "bird", a: [], "背面": "鳥"});
if (c3.q !== "bird" || c3.a !== "鳥")
  throw new Error("twin " + JSON.stringify(c3));
const c4 = m.cleanCard(
  {q: "keep", "題目": "drop", a: "keep-a"});
if (c4.q !== "keep") throw new Error("canonical wins");
const pack = m.makeSharePack([{"正面": "dog", "背面": "狗"}]);
if (pack.cards[0].question !== "dog" ||
    pack.cards[0].answer !== "狗")
  throw new Error("share " + JSON.stringify(pack.cards));
const rows = m.parseGeminiCards(JSON.stringify(
  [{"題目": "apple", "答案": "蘋果"}]));
if (rows[0].q !== "apple" || rows[0].a !== "蘋果")
  throw new Error("gemini " + JSON.stringify(rows));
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
