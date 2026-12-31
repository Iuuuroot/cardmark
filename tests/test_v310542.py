"""v3.10.542: share pack re-checked.

The pack written the way it reads is the same pack:
類型: 分享包 / 版本: v1, images as one note or a map,
an image under src / 圖片 on the 答案 side, and
填空: 開啟 were rejected / lost / un-clozed; the maker
and share message read a deck object, map or bare card
and a lines/{text} name as an empty "CardMark deck";
a standard-base64 or CM1：… code reported damaged.
"""
import base64
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CARDS = [{"question": "apple", "answer": "蘋果"},
         {"question": "cat", "answer": "貓"}]
PACK = f.make_share_pack(CARDS, name="Fruit")


class V310542Share(unittest.TestCase):
    def test_make_deck_shapes_and_name_shapes(self):
        made = f.make_share_pack(
            {"牌組名稱": "Fruit", "卡片": CARDS})
        self.assertEqual(made["card_count"], 2)
        self.assertEqual(made["name"], "Fruit")
        self.assertEqual(f.make_share_pack(
            {"c1": CARDS[0]})["card_count"], 1)
        self.assertEqual(f.make_share_pack(
            CARDS[0])["card_count"], 1)
        for name in (["My", "Deck"], {"text": "My Deck"}):
            self.assertEqual(f.make_share_pack(
                CARDS, name=name)["name"], "My Deck")
        # An explicit name still wins over the deck's.
        self.assertEqual(f.make_share_pack(
            {"牌組名稱": "Fruit", "卡片": CARDS},
            name="Other")["name"], "Other")

    def test_kind_and_version_spellings(self):
        for mut in ({"kind": "share", "share_version": 1},
                    {"類型": "分享包", "版本": "v1"},
                    {"kind": "junk", "Kind": "cardmark-share",
                     "share_version": "junk", "版本": "1.0"},
                    {"kind": "cardmark-share",
                     "share_version": "第1版"}):
            pack = dict(PACK)
            pack.pop("kind", None)
            pack.pop("share_version", None)
            pack.update(mut)
            self.assertEqual(
                f.parse_share_pack(pack)["card_count"], 2, mut)
        # A backup is still not a share pack; a newer
        # version under any spelling still says update.
        with self.assertRaises(ValueError):
            f.parse_share_pack(
                dict(PACK, kind="cardmark-backup"))
        with self.assertRaises(ValueError):
            pack = dict(PACK)
            pack.pop("share_version")
            f.parse_share_pack(dict(pack, 版本=2))

    def test_image_shapes(self):
        parsed = f.parse_share_pack(dict(PACK, images=[{
            "圖片": "x.png", "side": "答案",
            "card_index": "１", "alt": ["a", "b"]}]))
        self.assertEqual(parsed["images"], [{
            "card_index": 1, "side": "answer",
            "alt": "a b", "reference": "x.png"}])  # alt one line
        for images in ({"src": "x.png"}, "x.png",
                       {"i1": {"url": "x.png"}},
                       [{"reference": "x.png"}]):
            parsed = f.parse_share_pack(
                dict(PACK, images=images))
            self.assertEqual(
                parsed["images"][0]["reference"], "x.png",
                images)
        # Junk images still derive from the card text.
        pack = f.make_share_pack(
            [{"q": "![alt](pic.png)", "a": "x"}])
        parsed = f.parse_share_pack(
            dict(pack, images="junk-no-ref"))
        self.assertEqual(
            parsed["images"][0]["reference"],
            "junk-no-ref")

    def test_cloze_and_truncated_words(self):
        parsed = f.parse_share_pack(dict(
            PACK,
            cards=[dict(CARDS[0], 填空="開啟"),
                   dict(CARDS[1], cloze=False, 填空=True)],
            truncated="開啟"))
        self.assertEqual(
            [c.cloze for c in parsed["cards"]],
            [True, True])
        self.assertTrue(parsed["truncated"])
        self.assertTrue(f.share_pack_preview(
            dict(PACK, truncated="開啟"))["truncated"])
        # 關閉 / junk stay off.
        parsed = f.parse_share_pack(dict(
            PACK, cards=[dict(CARDS[0], 填空="關閉")],
            truncated="junk"))
        self.assertFalse(parsed["cards"][0].cloze)
        self.assertFalse(parsed["truncated"])

    def test_share_text_shapes(self):
        text = f.share_text(
            {"牌組名稱": "水果", "卡片": CARDS,
             "images": {"src": "x.png"}},
            include_code=False)
        self.assertIn("水果（2 張卡）", text)
        self.assertIn("1 個圖片引用", text)
        text = f.share_text(
            {"name": ["My", "Deck"], "cards": CARDS[0]},
            include_code=False)
        self.assertIn("My Deck（1 張卡）", text)

    def test_share_code_spellings(self):
        code = f.encode_share_code(PACK)
        token = code[4:]
        std = base64.b64encode(base64.urlsafe_b64decode(
            token + "=" * (-len(token) % 4))).decode()
        for variant in ("CM1." + std, "CM1：" + token,
                        "CM1-" + token, "CM1. " + token):
            self.assertEqual(
                f.decode_share_code(variant)["card_count"],
                2, variant[:12])
        with self.assertRaises(ValueError):
            f.decode_share_code("CM1. not-a-real-code!!!")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const assert = require("assert");
const cards = [{ q: "apple", a: "蘋果" },
               { q: "cat", a: "貓" }];
const made = m.makeSharePack(
  { "牌組名稱": "Fruit", "卡片": cards });
assert.equal(made.card_count, 2);
assert.equal(made.name, "Fruit");
assert.equal(m.makeSharePack(cards[0]).card_count, 1);
assert.equal(m.makeSharePack(
  cards, ["My", "Deck"]).name, "My Deck");
const pack = m.makeSharePack(cards, "Fruit");
const alias = { ...pack };
delete alias.kind; delete alias.share_version;
alias["類型"] = "分享包"; alias["版本"] = "v1";
assert.equal(m.parseSharePack(alias).cardCount, 2);
assert.throws(() => m.parseSharePack(
  { ...pack, kind: "cardmark-backup" }),
  /not a CardMark share pack/);
const img = m.parseSharePack({ ...pack, images: [{
  "圖片": "x.png", side: "答案", card_index: "１",
  alt: ["a", "b"] }] });
assert.equal(img.images[0].side, "answer");
assert.equal(img.images[0].card_index, 1);
const cloze = m.parseSharePack({ ...pack,
  cards: [{ q: "a", a: "b", "填空": "開啟" }],
  truncated: "開啟" });
assert.equal(cloze.cards[0].cloze, true);
assert.equal(cloze.truncated, true);
const text = m.shareText(
  { "牌組名稱": "水果", "卡片": cards,
    images: { src: "x.png" } }, "zh", false);
assert.ok(text.includes("水果（2 張卡）"), text);
assert.ok(text.includes("1 個圖片引用"), text);
const code = m.encodeShareCode(pack);
const token = code.slice(4);
const std = Buffer.from(
  token.replace(/-/g, "+").replace(/_/g, "/"),
  "base64").toString("base64");
assert.equal(m.decodeShareCode("CM1." + std).cardCount, 2);
assert.equal(m.decodeShareCode(
  "CM1：" + token).cardCount, 2);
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
