"""Headless tests for v2.8.0 photo cards.

Contract: a photo card is plain Markdown (``Q: ![photo](assets/...)``)
that parses, checks and schedules like any card; uploading copies the
photo into the deck's ``assets/`` folder with a collision-proof
timestamped name and appends the card; missing photos and a missing
Pillow degrade to placeholders/warnings, never errors.
"""

import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import flashdrill
import flashdrill_app as app

NOW = datetime(2026, 12, 25, 15, 45, 0)


class TestImageParsing(unittest.TestCase):
    def test_extract_and_split_segments(self):
        text = "What is this?\n![photo](assets/cat.jpg)\nLook closely"
        self.assertEqual(flashdrill.extract_images(text),
                         [("photo", "assets/cat.jpg")])
        self.assertEqual(
            flashdrill.split_image_segments(text),
            [("text", "What is this?\n"),
             ("image", "photo", "assets/cat.jpg"),
             ("text", "\nLook closely")])

    def test_image_with_title_and_angle_path(self):
        text = '![a](<my photo.png> "caption") ![b](x.webp)'
        self.assertEqual(flashdrill.extract_images(text),
                         [("a", "my photo.png"), ("b", "x.webp")])

    def test_photo_card_parses_like_any_card(self):
        cards, issues = flashdrill.parse_text(
            "Q: ![photo](assets/cat.jpg)\n這是什麼？\n"
            "A: 貓\nTags: animal cute\n", "deck.md")
        self.assertEqual(issues, [])
        self.assertEqual(len(cards), 1)
        self.assertIn("![photo](assets/cat.jpg)", cards[0].question)
        self.assertEqual(cards[0].answer, "貓")
        self.assertEqual(cards[0].tags, ["animal", "cute"])

    def test_resolve_relative_to_deck_and_reject_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "a" / "deck.md"
            self.assertEqual(
                flashdrill.resolve_image_path(str(deck),
                                              "assets/cat.jpg"),
                (Path(tmp) / "a" / "assets" / "cat.jpg").resolve())
        self.assertIsNone(flashdrill.resolve_image_path(
            "deck.md", "https://example.com/cat.jpg"))
        self.assertIsNone(flashdrill.resolve_image_path(
            "deck.md", "data:image/png;base64,AAAA"))

    def test_missing_image_warns_but_check_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text("Q: ![photo](assets/gone.jpg)\nA: 貓\n",
                            encoding="utf-8")
            cards, issues = flashdrill.parse_text(
                deck.read_text(encoding="utf-8"), str(deck))
            self.assertEqual(flashdrill.check_cards(cards, issues), [])
            warnings = flashdrill.image_warnings(cards)
            self.assertEqual(len(warnings), 1)
            self.assertIn("warning: image not found", str(warnings[0]))
            # CLI --check: warning printed, exit code still 0.
            self.assertEqual(flashdrill.main([str(deck), "--check"]), 0)

    def test_existing_image_no_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / "assets"
            assets.mkdir()
            (assets / "cat.jpg").write_bytes(b"\xff\xd8\xff")
            cards, _ = flashdrill.parse_text(
                "Q: ![photo](assets/cat.jpg)\nA: 貓\n",
                str(Path(tmp) / "deck.md"))
            self.assertEqual(flashdrill.image_warnings(cards), [])

    def test_typed_answer_ignores_photo_markdown(self):
        self.assertEqual(
            flashdrill.normalize_answer("![photo](assets/cat.jpg) 貓"),
            flashdrill.normalize_answer("貓"))


class TestPhotoCardFormat(unittest.TestCase):
    def test_format_round_trip(self):
        block = flashdrill.format_photo_card(
            "assets/cat-20261225-154500.jpg", "這是什麼？", "貓",
            ["Animal", "#cute"])
        self.assertTrue(block.startswith(
            "Q: ![photo](assets/cat-20261225-154500.jpg)\n"))
        cards, issues = flashdrill.parse_text(block, "deck.md")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].answer, "貓")
        self.assertEqual(cards[0].tags, ["animal", "cute"])

    def test_format_without_question_or_tags(self):
        block = flashdrill.format_photo_card("assets/x.png", "", "答案")
        cards, issues = flashdrill.parse_text(block, "deck.md")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].question, "![photo](assets/x.png)")


class TestAssetNaming(unittest.TestCase):
    def test_timestamped_sanitised_name(self):
        self.assertEqual(
            app.photo_asset_name("IMG_1234.JPG", NOW),
            "img-1234-20261225-154500.jpg")
        self.assertEqual(app.photo_asset_name("我的照片.png", NOW),
                         "photo-20261225-154500.png")

    def test_collision_gets_counter(self):
        existing = ["cat-20261225-154500.jpg",
                    "cat-20261225-154500-2.jpg"]
        self.assertEqual(app.photo_asset_name("cat.jpg", NOW, existing),
                         "cat-20261225-154500-3.jpg")

    def test_is_photo_file(self):
        for name in ("a.jpg", "a.JPEG", "a.png", "a.webp", "a.gif",
                     "a.bmp"):
            self.assertTrue(app.is_photo_file(Path(name)), name)
        self.assertFalse(app.is_photo_file(Path("a.md")))

    def test_parse_tag_input(self):
        self.assertEqual(app.parse_tag_input("#Cat, cute  animal"),
                         ["animal", "cat", "cute"])
        self.assertEqual(app.parse_tag_input(""), [])


class TestSavePhotoCard(unittest.TestCase):
    def test_copies_to_assets_and_appends(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            photo = root / "IMG_0001.jpg"
            photo.write_bytes(b"\xff\xd8fake-jpeg")
            deck = root / "deck.md"
            deck.write_text("Q: old?\nA: old\n", encoding="utf-8")
            asset, block = app.save_photo_card(
                photo, deck, "這是什麼？", "貓", ["animal"], now=NOW)
            self.assertEqual(asset.parent, root / "assets")
            self.assertEqual(asset.read_bytes(), b"\xff\xd8fake-jpeg")
            cards, issues = flashdrill.parse_text(
                deck.read_text(encoding="utf-8"), str(deck))
            self.assertEqual(issues, [])
            self.assertEqual(len(cards), 2)
            self.assertIn(f"assets/{asset.name}", cards[1].question)
            self.assertEqual(cards[1].answer, "貓")

    def test_creates_deck_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            photo = root / "cat.png"
            photo.write_bytes(b"\x89PNG")
            deck = root / "decks" / "my-photos.md"
            app.save_photo_card(photo, deck, "", "貓", now=NOW)
            self.assertTrue(deck.exists())
            self.assertTrue((deck.parent / "assets").is_dir())
            cards, _ = flashdrill.parse_text(
                deck.read_text(encoding="utf-8"), str(deck))
            self.assertEqual(len(cards), 1)

    def test_same_second_uploads_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            photo = root / "cat.jpg"
            photo.write_bytes(b"one")
            deck = root / "deck.md"
            first, _ = app.save_photo_card(photo, deck, "", "一", now=NOW)
            photo.write_bytes(b"two")
            second, _ = app.save_photo_card(photo, deck, "", "二", now=NOW)
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_bytes(), b"one")
            self.assertEqual(second.read_bytes(), b"two")


class TestAppStatePhoto(unittest.TestCase):
    def test_builtin_examples_target_personal_deck(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["FLASHDRILL_HOME"] = tmp
            try:
                state = app.AppState(
                    stats_file=Path(tmp) / "stats.json")
                state.load_builtin_examples()
                target = state.photo_target_deck()
                self.assertEqual(target,
                                 Path(tmp) / "decks" / "my-photos.md")
            finally:
                del os.environ["FLASHDRILL_HOME"]

    def test_add_photo_card_reloads_and_finds_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck = root / "deck.md"
            deck.write_text("Q: old?\nA: old\n", encoding="utf-8")
            photo = root / "cat.jpg"
            photo.write_bytes(b"\xff\xd8fake")
            state = app.AppState(stats_file=root / "stats.json")
            state.load_paths([deck])
            saved_deck, card = state.add_photo_card(
                photo, "這是什麼？", "貓", ["animal"], now=NOW)
            self.assertEqual(saved_deck, deck)
            self.assertEqual(card.answer, "貓")
            self.assertEqual(len(state.cards), 2)
            self.assertIn(card, state.cards)


class TestDecodeFallback(unittest.TestCase):
    def test_fit_image_size_preserves_aspect_no_upscale(self):
        self.assertEqual(app.fit_image_size(4000, 3000, 800, 320),
                         (427, 320))
        self.assertEqual(app.fit_image_size(3000, 4000, 800, 320),
                         (240, 320))
        self.assertEqual(app.fit_image_size(100, 50, 800, 320),
                         (100, 50))

    def test_decode_plan_without_pillow(self):
        self.assertEqual(app.photo_decode_plan(Path("a.jpg"), False),
                         "none")
        self.assertEqual(app.photo_decode_plan(Path("a.webp"), False),
                         "none")
        self.assertEqual(app.photo_decode_plan(Path("a.png"), False),
                         "tk")
        self.assertEqual(app.photo_decode_plan(Path("a.gif"), False),
                         "tk")
        self.assertEqual(app.photo_decode_plan(Path("a.jpg"), True),
                         "pillow")

    def test_load_missing_or_corrupt_photo_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gone.jpg"
            self.assertIsNone(app.load_tk_photo(missing, 400, 300))
            corrupt = Path(tmp) / "bad.jpg"
            corrupt.write_bytes(b"not an image")
            self.assertIsNone(app.load_tk_photo(corrupt, 400, 300))

    def test_camera_icon_registered(self):
        self.assertIn("camera", app.ICONS)
        self.assertEqual(app.CONTROL_ICONS["photo"], "camera")

    def test_photo_strings_bilingual(self):
        for key in ("photo", "photo_title", "photo_answer",
                    "photo_saved", "photo_missing", "cancel"):
            self.assertIn(key, app.STRINGS["zh"])
            self.assertIn(key, app.STRINGS["en"])


if __name__ == "__main__":
    unittest.main()
