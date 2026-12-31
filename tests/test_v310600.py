"""v3.10.600: share re-checked, the image list stops
at the importer's limit and says when it was cut
(plain words).

Making a pack listed every photo reference with no
limit: 30,000 references shipped 30,000 image notes
with truncated false and the importer silently kept
20,000.  A 5,000-char alt / reference shipped whole
from the maker and from a pack with no image list,
although a listed note capped at 500 / 2,000, and
100,000-char pack metadata previewed whole.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def big_cards():
    q = " ".join(f"![a{i}](x{i}.png)" for i in range(30))
    return [{"question": q, "answer": "b"}
            for _ in range(1000)]


class ShareImageCapTest(unittest.TestCase):
    def test_maker_caps_list_and_says_truncated(self):
        pack = f.make_share_pack(big_cards(), "d")
        self.assertEqual(len(pack["images"]),
                         2 * f.SHARE_MAX_CARDS)
        self.assertTrue(pack["truncated"])
        parsed = f.parse_share_pack(pack)
        self.assertEqual(len(parsed["images"]),
                         2 * f.SHARE_MAX_CARDS)
        self.assertTrue(parsed["truncated"])

    def test_maker_caps_alt_and_reference(self):
        pack = f.make_share_pack(
            [{"question": "![" + "x" * 5000 + "]("
              + "a" * 5000 + ".png)", "answer": "b"}], "d")
        self.assertEqual(len(pack["images"][0]["alt"]), 500)
        self.assertEqual(
            len(pack["images"][0]["reference"]), 2000)
        self.assertTrue(pack["truncated"])
        # Card text itself is untouched.
        self.assertIn("x" * 5000,
                      pack["cards"][0]["question"])

    def test_derived_caps_alt_and_reference(self):
        pack = {"kind": "cardmark-share",
                "share_version": 1, "name": "d",
                "cards": [{"question": "![" + "x" * 5000
                           + "](" + "a" * 5000 + ".png)",
                           "answer": "b"}]}
        parsed = f.parse_share_pack(pack)
        self.assertEqual(len(parsed["images"][0]["alt"]), 500)
        self.assertEqual(
            len(parsed["images"][0]["reference"]), 2000)
        self.assertTrue(parsed["truncated"])

    def test_metadata_caps(self):
        pack = {"kind": "cardmark-share",
                "share_version": 1, "name": "d",
                "cards": [{"question": "q", "answer": "a"}],
                "exported_at": "x" * 100000,
                "app_version": "y" * 100000,
                "image_note": "z" * 100000}
        parsed = f.parse_share_pack(pack)
        self.assertEqual(len(parsed["exported_at"]), 120)
        self.assertEqual(len(parsed["app_version"]), 120)
        self.assertEqual(len(parsed["image_note"]), 2000)

    def test_ordinary_pack_unchanged(self):
        pack = f.make_share_pack(
            [{"question": "![cat](assets/cat.png)",
              "answer": "a"}], "d")
        self.assertEqual(pack["images"], [{
            "card_index": 0, "side": "question",
            "alt": "cat",
            "reference": "assets/cat.png"}])
        self.assertFalse(pack["truncated"])
        parsed = f.parse_share_pack(pack)
        self.assertFalse(parsed["truncated"])
        self.assertEqual(parsed["image_note"],
                         f.SHARE_IMAGE_NOTE)

    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const q = Array.from({ length: 30 },
  (_, i) => `![a${i}](x${i}.png)`).join(" ");
const cards = Array.from({ length: 1000 },
  () => ({ q, a: "b" }));
const pack = m.makeSharePack(cards, "d");
const long = m.makeSharePack(
  [{ q: "![" + "x".repeat(5000) + "](" +
        "a".repeat(5000) + ".png)", a: "b" }], "d");
const derived = m.parseSharePack({
  kind: "cardmark-share", share_version: 1, name: "d",
  cards: [{ question: "![" + "x".repeat(5000) + "](" +
            "a".repeat(5000) + ".png)",
            answer: "b" }] });
const meta = m.parseSharePack({
  kind: "cardmark-share", share_version: 1, name: "d",
  cards: [{ question: "q", answer: "a" }],
  exported_at: "x".repeat(100000),
  app_version: "y".repeat(100000),
  image_note: "z".repeat(100000) });
const ordinary = m.makeSharePack(
  [{ q: "![cat](assets/cat.png)", a: "a" }], "d");
console.log(JSON.stringify({
  madeCount: pack.images.length,
  madeTruncated: pack.truncated,
  longAlt: [...long.images[0].alt].length,
  longRef: [...long.images[0].reference].length,
  longTruncated: long.truncated,
  derivedAlt: [...derived.images[0].alt].length,
  derivedRef: [...derived.images[0].reference].length,
  derivedTruncated: derived.truncated,
  meta: [[...meta.exportedAt].length,
         [...meta.appVersion].length,
         [...meta.imageNote].length],
  ordinary: ordinary.images,
  ordinaryTruncated: ordinary.truncated,
}));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["madeCount"],
                         2 * f.SHARE_MAX_CARDS)
        self.assertTrue(out["madeTruncated"])
        self.assertEqual(
            (out["longAlt"], out["longRef"],
             out["longTruncated"]), (500, 2000, True))
        self.assertEqual(
            (out["derivedAlt"], out["derivedRef"],
             out["derivedTruncated"]), (500, 2000, True))
        self.assertEqual(out["meta"], [120, 120, 2000])
        self.assertEqual(out["ordinary"], [{
            "card_index": 0, "side": "question",
            "alt": "cat",
            "reference": "assets/cat.png"}])
        self.assertFalse(out["ordinaryTruncated"])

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
