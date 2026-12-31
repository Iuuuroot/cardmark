"""v3.10.556: share pack re-checked, the pack says
what lands and carries nothing else.

Web-copy separators stayed raw in share fields (desktop
also skipped display-safe), a Gemini key nested in a
card rode in the pack/code, the share message counted
blank cards and junk image notes, hint images were
never listed, and 答案面 / 第2張 read as question/0.
"""
import base64
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


PACK = f.make_share_pack(
    [{"question": "a\u0085b\u2028c\u202ed",
      "answer": "x\vy",
      "hint": "h\u0085![h](hint.png)"}], name="D")


class ShareRecheckTest(unittest.TestCase):
    def test_separators_break_and_marks_heal(self):
        card = PACK["cards"][0]
        self.assertEqual(card["question"], "a\nb\nc\ufffdd")
        self.assertEqual(card["answer"], "x\ny")
        self.assertTrue(card["hint"].startswith("h\n"))
        parsed = f.parse_share_pack(json.dumps(PACK))
        self.assertEqual(parsed["cards"][0].question,
                         "a\nb\nc\ufffdd")

    def test_nested_secret_never_rides(self):
        pack = {**PACK, "cards": [
            {**PACK["cards"][0],
             "gemini_api_key": "SECRET",
             "meta": {"api_key": "SECRET2"}}],
            "images": [{"reference": "x.png",
                        "api_key": "SECRET3"}]}
        self.assertNotIn("SECRET", f.share_pack_json(pack))
        raw = base64.urlsafe_b64decode(
            f.encode_share_code(pack)[4:] + "==")
        self.assertNotIn(b"SECRET", raw)

    def test_message_counts_what_lands(self):
        text = f.share_text(
            {"name": "D",
             "cards": [{"question": "", "answer": ""},
                       {"question": "q", "answer": "a"}],
             "images": [{"junk": 1}, "x.png", ""]},
            include_code=False)
        self.assertIn("D（1 張卡）", text)
        self.assertIn("列出 1 個圖片引用", text)

    def test_hint_images_and_plain_side_index(self):
        self.assertEqual(
            [i["side"] for i in PACK["images"]], ["hint"])
        # v3.10.570: the note's card must exist in the pack.
        two = {**PACK, "cards": PACK["cards"] * 2}
        parsed = f.parse_share_pack({**two, "images": [
            {"card_index": "第2張", "side": "答案面",
             "reference": "x.png"}]})
        self.assertEqual(parsed["images"][0]["card_index"], 1)
        self.assertEqual(parsed["images"][0]["side"], "answer")
        # Derived from text when no notes ride along.
        derived = f.parse_share_pack(
            {**PACK, "images": []})
        self.assertEqual(
            [i["side"] for i in derived["images"]], ["hint"])

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.556 share tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const pack = m.makeSharePack([
  { q: "a\\u0085b", a: "x\\vy",
    hint: "![h](hint.png)" }], "D");
const code = m.encodeShareCode({ ...pack,
  cards: [{ ...pack.cards[0], api_key: "SECRET" }] });
const text = m.shareText({ name: "D",
  cards: [{ q: "", a: "" }, { q: "q", a: "a" }],
  images: [{ junk: 1 }, "x.png"] }, "zh", false);
const parsed = m.parseSharePack({ ...pack,
  cards: [pack.cards[0], pack.cards[0]],
  images: [{ card_index: "第2張", side: "答案面",
             reference: "x.png" }] });
console.log(JSON.stringify({
  q: pack.cards[0].question,
  sides: pack.images.map((i) => i.side),
  secret: Buffer.from(code.slice(4), "base64url")
    .toString("utf8").includes("SECRET"),
  one: text.includes("（1 張卡）"),
  idx: parsed.images[0].card_index,
  side: parsed.images[0].side }));
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(got, {
            "q": "a\nb", "sides": ["hint"],
            "secret": False, "one": True,
            "idx": 1, "side": "answer"})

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
            self.assertNotIn("v3.10.551 —", notes)


if __name__ == "__main__":
    unittest.main()
