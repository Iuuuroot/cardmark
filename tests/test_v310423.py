"""v3.10.423: share pack / share code in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class SharePlainWords(unittest.TestCase):
    def test_desktop_copy_code_too_big_is_caught(self):
        # encode_share_code raises for a huge pack; the click
        # handler used to let it escape with no feedback.
        self.assertIn("try:\n                code = "
                      "flashdrill.encode_share_code(pack)", APP)
        pack = flashdrill.make_share_pack(
            [flashdrill.Card("q" * 90000, "a" * 90000)] * 3)
        with self.assertRaises(ValueError):
            flashdrill.encode_share_code(pack)

    def test_mobile_code_tries_every_candidate(self):
        self.assertIn("try every CM1. candidate", JS)
        self.assertIn('while ((match = re.exec(', JS)
        # Desktop already did; keep both honest.
        pack = flashdrill.make_share_pack(
            [flashdrill.Card("apple", "蘋果")], name="T")
        code = flashdrill.encode_share_code(pack)
        parsed = flashdrill.decode_share_code(
            "CM1.abc 重傳 " + code)
        self.assertEqual(parsed["card_count"], 1)

    def test_preview_says_what_was_cut_and_what_happens(self):
        for text in (JS, APP):
            self.assertIn("不會蓋掉你現在的牌組", text)
            self.assertIn("never replaces", text)
            self.assertIn("被截短了", text)
        self.assertIn('parsed.get("dropped_cards")', APP)
        self.assertIn('parsed.get("truncated_cards")', APP)
        self.assertIn("parsed.truncatedCards", JS)
        # Hint: small deck = code, big deck = file, photos
        # do not travel.
        self.assertIn("小牌組複製分享碼", JS)
        self.assertIn("小牌組複製分享碼", APP)
        self.assertIn("照片檔案不會跟著走", JS)

    def test_mobile_same_name_import_renames(self):
        self.assertIn("const finalName = uniqueDeckName(", JS)
        self.assertIn('toast(t("shareDone", { name: finalName,',
                      JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
