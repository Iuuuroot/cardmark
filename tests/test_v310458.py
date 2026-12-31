"""v3.10.458: share re-check — no fake share-code line.

The phone kept newlines in the pack name, so a deck name
with a line break printed a fake "分享碼： CM1.…" line
ahead of the real one in the share text (desktop already
collapsed names to one line).  Embedded photo cards also
counted as missing image files in the import preview, a
hostile pack could list 50,000 image references, the phone
encoder produced codes its own decoder rejects, long emoji
fields were cut mid-character, and exporting hid what the
share limits cut (desktop silently, phone shortened cards,
share text said "0 cards left out" for a shortened card).
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ShareRecheck(unittest.TestCase):
    def test_name_cannot_inject_share_code_line(self):
        # Desktop reference behaviour the phone now mirrors.
        pack = flashdrill.make_share_pack(
            [flashdrill.Card("a", "b")],
            name="Deck\n分享碼：\nCM1.fakefake")
        self.assertNotIn("\n", pack["name"])
        text = flashdrill.share_text(pack, "zh",
                                     include_code=False)
        self.assertNotIn("\n分享碼：\nCM1.fakefake", text)
        # Phone: make/parse/share-text all single-line.
        self.assertIn("function shareSingleLine", JS)
        self.assertIn("shareSingleLine(name)", JS)
        self.assertIn("shareSingleLine(deckName(data))", JS)
        # v3.10.542: 牌組名稱 / title and lines/{text}
        # names too (deckName), still single-line.
        self.assertIn("deckName(pack || {})", JS)
        # Share text counts the actual cards, not a
        # hand-written card_count.
        self.assertIn("deckCards(pack || {})", JS)

    def test_embedded_photo_not_missing_and_images_capped(self):
        pack = {"kind": "cardmark-share", "share_version": 1,
                "name": "x",
                "cards": [{"question":
                           "![p](data:image/jpeg;base64,AAAA) ?",
                           "answer": "cat"}]}
        self.assertEqual(
            flashdrill.parse_share_pack(pack)["images"], [])
        # Phone derive branch skips data: and both branches
        # cap at 2 * SHARE_MAX_CARDS like desktop.
        self.assertIn("/^data:/i.test(img.reference)) continue",
                      JS)
        self.assertGreaterEqual(
            JS.count("images.length >= 2 * SHARE_MAX_CARDS"), 2)

    def test_encoder_refuses_what_decoder_rejects(self):
        pack = flashdrill.make_share_pack(
            [flashdrill.Card("x" * 90000, "y" * 90000)], "big")
        with self.assertRaises(ValueError):
            flashdrill.encode_share_code(pack)
        # Phone encoder throws the same message, and callers
        # refuse by size floor before encoding a photo deck.
        self.assertIn('throw new Error("share code is too '
                      'large")', JS)
        self.assertIn("function sharePackTextFloor", JS)
        self.assertIn("sharePackTextFloor(pack) <= 6000", JS)
        self.assertIn("sharePackTextFloor(pack) > 6000", JS)
        # Fields cap by code point, never splitting a pair.
        self.assertIn("function shareSliceField", JS)
        self.assertIn("[...text].slice(0, SHARE_MAX_FIELD)",
                      JS)

    def test_export_and_share_text_name_what_was_cut(self):
        pack = flashdrill.make_share_pack(
            [flashdrill.Card("x" * 100001, "b")], "d")
        self.assertEqual(pack["dropped_cards"], 0)
        self.assertEqual(pack["truncated_cards"], 1)
        en = flashdrill.share_text(pack, "en",
                                   include_code=False)
        self.assertIn("1 long card(s) shortened", en)
        self.assertNotIn("0 card(s) left out", en)
        zh = flashdrill.share_text(pack, "zh",
                                   include_code=False)
        self.assertIn("1 張太長的卡被截短", zh)
        # Desktop export sheet discloses dropped + shortened
        # before exporting; phone sheet shows shortened too.
        block = APP[APP.index("pack = self.state."
                              "make_share_pack()"):]
        block = block[:block.index("def close()")]
        self.assertIn('"share_dropped"', block)
        self.assertIn('"share_truncated"', block)
        sheet = JS[JS.index("function refreshShareSheet"):]
        sheet = sheet[:sheet.index("function closeShareSheet")]
        self.assertIn('t("shareTruncated"', sheet)

    def test_version_consistent(self):
        import json
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = (ROOT / ".github/workflows" / wf).read_text()
            # v3.10.459: top note moves on each version;
            # this guard only keeps the shared markers.
            self.assertIn(f"v{version} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
