"""v3.10.585: share re-checked, a titled photo is
listed in the pack and a parenthesised file name
stays whole (plain words).

A phone-made share pack read card photos with a
simpler pattern than the renderer:
![cat](assets/cat.png "title") listed no image and
the share message warned about nothing, while
![dog](assets/dog(1).png) was listed as assets/dog(1.
Derived image notes also capped only on the phone
(silently), never on desktop.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CARDS = [
    {"question": '![cat](assets/cat.png "title")',
     "answer": "a"},
    {"question": "![dog](assets/dog(1).png)",
     "answer": "a"},
    {"question": "![x](<assets/my cat.png> 't')",
     "answer": "a"},
]
REFS = ["assets/cat.png", "assets/dog(1).png",
        "assets/my cat.png"]


class ShareImageGrammarTest(unittest.TestCase):
    def test_desktop_maker_lists_titled_and_paren(self):
        pack = f.make_share_pack(CARDS, "x")
        self.assertEqual(
            [img["reference"] for img in pack["images"]],
            REFS)
        self.assertIn("3 個圖片引用",
                      f.share_text(pack, "zh", False))

    def test_desktop_parse_derives_same_refs(self):
        pack = {"kind": "cardmark-share",
                "share_version": 1, "name": "x",
                "cards": CARDS}
        parsed = f.parse_share_pack(pack)
        self.assertEqual(
            [img["reference"] for img in parsed["images"]],
            REFS)
        self.assertEqual(
            f.share_pack_preview(pack)["image_count"], 3)

    def test_embedded_titled_photo_not_missing(self):
        pack = f.make_share_pack(
            [{"question":
              '![p](data:image/png;base64,AAAA "t") ?',
              "answer": "a"}], "x")
        self.assertEqual(pack["images"], [])

    def test_derived_notes_cap_and_say_truncated(self):
        q = " ".join("![a](b.png)" for _ in range(8000))
        pack = {"kind": "cardmark-share",
                "share_version": 1, "name": "x",
                "cards": [{"question": q, "answer": "a"}] * 3}
        parsed = f.parse_share_pack(pack)
        self.assertEqual(len(parsed["images"]),
                         2 * f.SHARE_MAX_CARDS)
        self.assertTrue(parsed["truncated"])
        pack["cards"] = pack["cards"][:2]
        parsed = f.parse_share_pack(pack)
        self.assertEqual(len(parsed["images"]), 16000)
        self.assertFalse(parsed["truncated"])

    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const cards = [
  { q: '![cat](assets/cat.png "title")', a: "a" },
  { q: "![dog](assets/dog(1).png)", a: "a" },
  { q: "![x](<assets/my cat.png> 't')", a: "a" },
];
const pack = m.makeSharePack(cards, "x");
const parsed = m.parseSharePack({
  kind: "cardmark-share", share_version: 1, name: "x",
  cards: cards.map((c) => ({ question: c.q,
                             answer: c.a })) });
const q = Array(8000).fill("![a](b.png)").join(" ");
const big = m.parseSharePack({
  kind: "cardmark-share", share_version: 1, name: "x",
  cards: Array(3).fill({ question: q, answer: "a" }) });
console.log(JSON.stringify({
  made: pack.images.map((i) => i.reference),
  text: m.shareText(pack, "en", false),
  derived: parsed.images.map((i) => i.reference),
  bigCount: big.images.length, bigTruncated: big.truncated,
}));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["made"], REFS)
        self.assertIn("3 image references", out["text"])
        self.assertEqual(out["derived"], REFS)
        self.assertEqual(out["bigCount"],
                         2 * f.SHARE_MAX_CARDS)
        self.assertTrue(out["bigTruncated"])

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
