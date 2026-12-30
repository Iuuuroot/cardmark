"""v3.10.466: card editing re-checked — cloze carries its
answer, photos kept aside, unchanged save is a no-op.

Typing 法國首都是{{巴黎}} in the add/edit form used to
refuse to save until the same word was typed again in the
answer box, while import derived it; a labelled cover
saved an empty answer on the phone and was refused on
desktop, and {{c1::Paris::city}} derived the raw Anki
syntax as the stored answer.  Desktop edit also showed
the raw photo markdown in the text boxes, a second phone
photo sat raw in the box, saving an unchanged edit
restarted practice, and an over-cap paste could fill
phone storage and fail every later save.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class FormAnswer(unittest.TestCase):
    def test_typed_cloze_derives_answer(self):
        self.assertEqual(
            flashdrill.card_form_answer("法國首都是{{巴黎}}", ""),
            "巴黎")
        self.assertIsNone(flashdrill.card_form_problem(
            "法國首都是{{巴黎}}", ""))
        self.assertEqual(
            flashdrill.card_form_answer(
                "The capital is {{c1::Paris::city}}", ""), "Paris")
        self.assertEqual(
            flashdrill.card_form_answer("{{巴黎}} 與 {{倫敦}}", ""),
            "巴黎; 倫敦")

    def test_labelled_cover_derives_answer(self):
        question = "![photo](assets/cat.jpg) {{occ:10,10,20,20:heart}}"
        self.assertEqual(
            flashdrill.card_form_answer(question, ""), "heart")
        self.assertIsNone(
            flashdrill.card_form_problem(question, ""))

    def test_unlabelled_cover_counts_filled(self):
        # Revealing the photo is the answer, like the phone
        # form always allowed.
        question = "![photo](assets/cat.jpg) {{occ:10,10,20,20}}"
        self.assertIsNone(
            flashdrill.card_form_problem(question, ""))

    def test_typed_answer_wins_and_blank_still_blocks(self):
        self.assertEqual(
            flashdrill.card_form_answer("{{巴黎}}", "Paris"), "Paris")
        self.assertEqual(
            flashdrill.card_form_problem("apple", ""), "answer")
        self.assertEqual(
            flashdrill.card_form_problem("", "蘋果"), "question")

    def test_deck_text_derives_clean_answer(self):
        cards, _issues = flashdrill.parse_text(
            "Q: The capital is {{c1::Paris::city}}\n", "x.md")
        self.assertEqual(cards[0].answer, "Paris")
        self.assertEqual(cards[0].question,
                         "The capital is [...]")


class TooLong(unittest.TestCase):
    def test_over_cap_field_named(self):
        big = "x" * (flashdrill.CARD_FIELD_MAX + 1)
        self.assertEqual(
            flashdrill.card_form_too_long(big, "a"), "question")
        self.assertEqual(
            flashdrill.card_form_too_long("q", big), "answer")
        self.assertEqual(
            flashdrill.card_form_too_long("q", "a", big), "hint")
        self.assertIsNone(flashdrill.card_form_too_long(
            "x" * flashdrill.CARD_FIELD_MAX, "a"))


class CardImages(unittest.TestCase):
    def test_extract_and_reattach(self):
        plain, images = flashdrill.extract_card_images(
            "![photo](assets/cat.jpg)\n這是什麼？")
        self.assertEqual(plain, "這是什麼？")
        self.assertEqual(images, ["![photo](assets/cat.jpg)"])
        self.assertEqual(
            flashdrill.with_card_images(plain, images),
            "![photo](assets/cat.jpg)\n這是什麼？")

    def test_every_image_kept_aside(self):
        plain, images = flashdrill.extract_card_images(
            "前 ![a](assets/1.jpg) 中 ![b](data:image/png;base64,AA) 後")
        self.assertEqual(len(images), 2)
        self.assertNotIn("data:", plain)
        self.assertNotIn("assets/", plain)

    def test_no_image_unchanged(self):
        self.assertEqual(
            flashdrill.extract_card_images("apple 蘋果"),
            ("apple 蘋果", []))


class Wiring(unittest.TestCase):
    def test_desktop_edit_keeps_photos_aside(self):
        self.assertIn("flashdrill.extract_card_images", APP)
        self.assertIn("edit_photo_kept", APP)
        self.assertIn("照片，儲存時會保留", APP)
        self.assertIn("flashdrill.card_form_answer(", APP)
        self.assertIn("flashdrill.card_form_too_long(", APP)
        self.assertIn("card_too_long", APP)

    def test_desktop_unchanged_save_closes(self):
        self.assertIn("question == base.question", APP)
        self.assertIn("answer == base.answer", APP)

    def test_mobile_mirror_and_wiring(self):
        self.assertIn("function cardFormAnswer(question, answer)", JS)
        self.assertIn("function cardFormTooLong(", JS)
        self.assertIn("editingExtraPhotos", JS)
        self.assertIn("unchangedEdit", JS)
        self.assertIn("cardTooLong", JS)
        self.assertIn("最多 100,000 個字", JS)
        self.assertIn("100,000 characters", JS)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
