"""v3.10.538: deck editing re-checked.

The deck written the way the deck form reads is the
same deck: 牌組名稱/卡片, title/items and deck_id
restored with the whole deck gone (backup) or as an
empty deck called "Deck" (phone), a name stored as
lines or {text: ...} healed to "Deck", and cards
stored as a {key: card} map or one bare card object
dropped the same way.  Any spelling counts now,
phone and desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310538DeckEditing(unittest.TestCase):
    def test_alias_keys_count(self):
        decks = f._clean_backup_decks([
            {"牌組名稱": "英文",
             "卡片": [{"q": "a", "a": "b"}],
             "deck_id": "d1"},
            {"title": "法文", "items": [], "編號": "d2"},
        ])
        self.assertEqual(decks[0]["name"], "英文")
        self.assertEqual(decks[0]["id"], "d1")
        self.assertEqual(len(decks[0]["cards"]), 1)
        self.assertEqual(decks[1]["name"], "法文")
        self.assertEqual(decks[1]["id"], "d2")

    def test_name_and_cards_shapes_count(self):
        decks = f._clean_backup_decks([
            {"name": ["英文", "單字"],
             "cards": {"c1": {"q": "a", "a": "b"}}},
            {"title": {"text": "法文"},
             "items": {"q": "a", "a": "b"}},
            {"name": {"junk": "x"}, "cards": []},
        ])
        self.assertEqual(decks[0]["name"], "英文 單字")
        self.assertEqual(len(decks[0]["cards"]), 1)
        self.assertEqual(decks[1]["name"], "法文")
        self.assertEqual(len(decks[1]["cards"]), 1)
        # Junk shape still counts as junk: fallback name.
        self.assertEqual(decks[2]["name"], "Deck")

    def test_junk_canonical_does_not_block_twin(self):
        decks = f._clean_backup_decks([
            {"name": "", "牌組名稱": "英文",
             "cards": "junk", "字卡": []},
            {"name": "keep", "title": "drop",
             "cards": [{"q": "a", "a": "b"}],
             "卡片": []},
        ])
        self.assertEqual(decks[0]["name"], "英文")
        self.assertEqual(decks[0]["cards"], [])
        self.assertEqual(decks[1]["name"], "keep")
        self.assertEqual(len(decks[1]["cards"]), 1)

    def test_share_pack(self):
        pack = f.make_share_pack(
            [{"q": "a", "a": "b"}], name="英文")
        pack["牌組名稱"] = pack.pop("name")
        pack["卡片"] = {"c1": pack.pop("cards")[0]}
        parsed = f.parse_share_pack(pack)
        self.assertEqual(parsed["name"], "英文")
        self.assertEqual(len(parsed["cards"]), 1)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const d1 = m.cleanDeck({"牌組名稱": "英文",
  "卡片": [{q: "a", a: "b"}], deck_id: "d1"});
if (d1.name !== "英文" || d1.id !== "d1" ||
    d1.cards.length !== 1 || "牌組名稱" in d1 ||
    "卡片" in d1 || "deck_id" in d1)
  throw new Error("alias " + JSON.stringify(d1));
const d2 = m.cleanDeck({name: ["英文", "單字"],
  cards: {c1: {q: "a", a: "b"}}});
if (d2.name !== "英文 單字" || d2.cards.length !== 1)
  throw new Error("shape " + JSON.stringify(d2));
const d3 = m.cleanDeck({name: "", "牌組名稱": "英文",
  cards: "junk", "字卡": []});
if (d3.name !== "英文" || d3.cards.length !== 0)
  throw new Error("twin " + JSON.stringify(d3));
const pack = m.makeSharePack([{q: "a", a: "b"}], "英文");
pack["牌組名稱"] = pack.name; delete pack.name;
pack["卡片"] = {c1: pack.cards[0]}; delete pack.cards;
const parsed = m.parseSharePack(pack);
if (parsed.name !== "英文" || parsed.cards.length !== 1)
  throw new Error("share " + JSON.stringify(parsed));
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
