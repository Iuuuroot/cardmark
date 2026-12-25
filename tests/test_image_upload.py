"""Headless tests for v2.9.0 image upload.

Contract: the Image menu offers single upload, multi upload and
clipboard paste; a batch walks an ``ImageUploadQueue`` one preview
sheet at a time (skip / cancel-all / filename-as-answer); the image
can live in the question or the answer; clipboard failures degrade
to a hint, never a crash.
"""

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import flashdrill
import flashdrill_app as app

NOW = datetime(2026, 12, 25, 15, 50, 0)


class TestPlacementFormat(unittest.TestCase):
    def test_image_in_question_default(self):
        block = flashdrill.format_photo_card(
            "assets/cat.jpg", "這是什麼？", "貓")
        cards, issues = flashdrill.parse_text(block, "deck.md")
        self.assertEqual(issues, [])
        self.assertIn("![photo](assets/cat.jpg)", cards[0].question)
        self.assertEqual(cards[0].answer, "貓")

    def test_image_in_answer(self):
        block = flashdrill.format_photo_card(
            "assets/cat.jpg", "哪種動物？", "就是牠", ["animal"],
            placement="answer")
        self.assertTrue(block.startswith("Q: 哪種動物？\n"))
        cards, issues = flashdrill.parse_text(block, "deck.md")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].question, "哪種動物？")
        self.assertIn("![photo](assets/cat.jpg)", cards[0].answer)
        self.assertIn("就是牠", cards[0].answer)
        self.assertEqual(cards[0].tags, ["animal"])

    def test_image_in_answer_without_answer_text(self):
        block = flashdrill.format_photo_card(
            "assets/cat.jpg", "看圖", "", placement="answer")
        cards, issues = flashdrill.parse_text(block, "deck.md")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].answer, "![photo](assets/cat.jpg)")

    def test_unknown_placement_rejected(self):
        with self.assertRaises(ValueError):
            flashdrill.format_photo_card(
                "assets/cat.jpg", "q", "a", placement="sideways")

    def test_typed_answer_ignores_answer_image(self):
        self.assertEqual(
            flashdrill.normalize_answer("![photo](assets/cat.jpg) 貓"),
            flashdrill.normalize_answer("貓"))


class TestUploadQueue(unittest.TestCase):
    def test_walk_skip_and_finish(self):
        queue = app.ImageUploadQueue(
            [Path("a.jpg"), Path("b.png"), Path("c.webp")])
        self.assertEqual(queue.total, 3)
        self.assertEqual(queue.current, Path("a.jpg"))
        self.assertTrue(queue.advance(card="card-a", deck=Path("d.md")))
        self.assertEqual(queue.current, Path("b.png"))
        self.assertTrue(queue.advance())  # skipped
        self.assertEqual(queue.remaining, [Path("c.webp")])
        self.assertFalse(queue.advance(card="card-c"))
        self.assertTrue(queue.done)
        self.assertIsNone(queue.current)
        self.assertEqual(queue.saved, ["card-a", "card-c"])
        self.assertEqual(queue.deck, Path("d.md"))

    def test_filename_answer(self):
        self.assertEqual(app.filename_answer(Path("red-cat_2.jpg")),
                         "red cat 2")
        self.assertEqual(app.filename_answer(Path("IMG_0001.png")),
                         "IMG 0001")
        self.assertEqual(app.filename_answer(Path("貓咪.jpg")), "貓咪")


class TestClipboard(unittest.TestCase):
    def test_empty_clipboard_returns_none(self):
        self.assertIsNone(app.grab_clipboard_image(grabber=lambda: None))

    def test_grab_failure_returns_none(self):
        def boom():
            raise RuntimeError("no clipboard")
        self.assertIsNone(app.grab_clipboard_image(grabber=boom))

    def test_copied_file_list_picks_first_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / "note.txt"
            note.write_text("hi", encoding="utf-8")
            photo = Path(tmp) / "cat.jpg"
            photo.write_bytes(b"\xff\xd8fake")
            grabbed = app.grab_clipboard_image(
                grabber=lambda: [str(note), str(photo)])
            self.assertEqual(grabbed, photo)

    def test_pasted_pixels_saved_as_png(self):
        if not app.PILLOW_AVAILABLE:
            self.skipTest("Pillow not installed")
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            target = app.grab_clipboard_image(
                grabber=lambda: Image.new("RGB", (8, 6), "red"),
                directory=Path(tmp), now=NOW)
            self.assertIsNotNone(target)
            self.assertTrue(target.is_file())
            self.assertEqual(target.suffix, ".png")
            with Image.open(target) as saved:
                self.assertEqual(saved.size, (8, 6))


class TestBatchSave(unittest.TestCase):
    def test_add_image_cards_batch_and_placement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck = root / "deck.md"
            deck.write_text("Q: old?\nA: old\n", encoding="utf-8")
            first = root / "cat.jpg"
            first.write_bytes(b"\xff\xd8one")
            second = root / "dog.png"
            second.write_bytes(b"\x89PNGtwo")
            state = app.AppState(stats_file=root / "stats.json")
            state.load_paths([deck])
            saved_deck, cards = state.add_image_cards([
                (first, "這是什麼？", "貓", ["animal"], "question"),
                (second, "哪種動物？", "", [], "answer"),
            ], now=NOW)
            self.assertEqual(saved_deck, deck)
            self.assertEqual(len(cards), 2)
            self.assertEqual(len(state.cards), 3)
            self.assertIn("assets/", cards[0].question)
            self.assertEqual(cards[0].answer, "貓")
            self.assertEqual(cards[1].question, "哪種動物？")
            self.assertIn("assets/", cards[1].answer)
            assets = sorted((root / "assets").iterdir())
            self.assertEqual(len(assets), 2)

    def test_quick_filename_items_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck = root / "deck.md"
            paths = []
            for name in ("red-cat.jpg", "blue-dog.jpg"):
                path = root / name
                path.write_bytes(b"\xff\xd8fake")
                paths.append(path)
            state = app.AppState(stats_file=root / "stats.json")
            state.load_paths([deck]) if deck.exists() else None
            _deck, cards = state.add_image_cards(
                [(p, "", app.filename_answer(p), (), "question")
                 for p in paths], now=NOW)
            self.assertEqual([c.answer for c in cards],
                             ["red cat", "blue dog"])


class TestImageMenuSurface(unittest.TestCase):
    def test_image_icons_registered(self):
        for glyph in ("image", "paste", "stack_images", "camera"):
            self.assertIn(glyph, app.ICONS)
        self.assertEqual(app.CONTROL_ICONS["image"], "camera")
        self.assertEqual(app.CONTROL_ICONS["photo_capture"], "camera")
        self.assertEqual(app.CONTROL_ICONS["image_upload_many"],
                         "stack_images")
        self.assertEqual(app.CONTROL_ICONS["image_paste"], "paste")

    def test_image_strings_bilingual(self):
        for key in ("image", "photo_capture", "image_upload",
                    "image_upload_many",
                    "image_paste", "image_placement",
                    "image_in_question", "image_in_answer",
                    "image_queue", "image_skip", "image_cancel_all",
                    "image_quick_filename", "image_paste_empty",
                    "images_saved"):
            self.assertIn(key, app.STRINGS["zh"], key)
            self.assertIn(key, app.STRINGS["en"], key)
        self.assertEqual(app.STRINGS["zh"]["image"], "拍照/圖片")
        self.assertIn("{count}", app.STRINGS["zh"]["images_saved"])
        self.assertIn("{current}", app.STRINGS["en"]["image_queue"])


class TestPhotoFirstMenu(unittest.TestCase):
    """v2.9.1: 拍照上傳 leads the popover; nothing square remains."""

    def test_menu_order_photo_first(self):
        keys = [key for key, _shortcut in app.IMAGE_MENU_ITEMS]
        self.assertEqual(keys, ["photo_capture", "image_upload",
                                "image_upload_many", "image_paste"])
        self.assertEqual(app.IMAGE_MENU_ITEMS[-1][1], "Ctrl+V")

    def test_photo_capture_bilingual(self):
        self.assertEqual(app.STRINGS["zh"]["photo_capture"], "拍照上傳")
        self.assertIn("photo", app.STRINGS["en"]["photo_capture"].lower())
        self.assertEqual(app.STRINGS["zh"]["image"], "拍照/圖片")
        self.assertIn("Photo", app.STRINGS["en"]["image"])

    def test_no_native_square_menu_or_combobox(self):
        import inspect
        source = inspect.getsource(app)
        self.assertNotIn("tk.Menu(", source)
        self.assertNotIn("ttk.Combobox(", source)
        for cls in ("RoundedPopover", "RoundedDropdown",
                    "RoundedEntry", "RoundedPanel"):
            self.assertTrue(hasattr(app, cls), cls)


if __name__ == "__main__":
    unittest.main()
