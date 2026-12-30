"""v3.10.426: Multiple choice in plain words."""
import pathlib
import random
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


def _mc(card, pool):
    return flashdrill.make_multiple_choice(
        card, [card] + pool, rng=random.Random(1))


class MultipleChoicePlainWords(unittest.TestCase):
    def test_photo_only_answer_never_raw_markup_option(self):
        photo = flashdrill.Card(
            "這是什麼?", "![cat](data:image/png;base64,AAAA)")
        occ = flashdrill.Card(
            "填空", "{{occ:0.1,0.1,0.2,0.2:巴黎}}")
        pool = [flashdrill.Card("q2", "狗"),
                flashdrill.Card("q3", "鳥")]
        self.assertIsNone(_mc(photo, pool))
        self.assertIsNone(_mc(occ, pool))
        self.assertIsNone(_mc(flashdrill.Card("q", ""), pool))
        # Photo + written meaning still asks, with the meaning.
        mixed = flashdrill.Card(
            "這是什麼?", "![cat](cat.png) 貓")
        built = _mc(mixed, pool)
        self.assertEqual(built["correct"], "貓")
        # Buildable filter agrees (own plain text required).
        deck = [photo, flashdrill.Card("a", "1"),
                flashdrill.Card("b", "2")]
        self.assertEqual(
            [c.question for c in
             flashdrill.mc_buildable_cards(deck)],
            ["a", "b"])

    def test_equivalent_answers_not_distractors(self):
        self.assertEqual(flashdrill.mc_equiv_key("2"),
                         flashdrill.mc_equiv_key("2.0"))
        self.assertEqual(flashdrill.mc_equiv_key("1,000"),
                         flashdrill.mc_equiv_key("1000"))
        self.assertEqual(flashdrill.mc_equiv_key("1/2"),
                         flashdrill.mc_equiv_key("0.5"))
        self.assertNotEqual(flashdrill.mc_equiv_key("50%"),
                            flashdrill.mc_equiv_key("0.5"))
        self.assertIsNone(flashdrill.mc_equiv_key("Paris"))
        built = _mc(flashdrill.Card("1+1", "2"), [
            flashdrill.Card("q2", "2.0"),
            flashdrill.Card("q3", "3"),
            flashdrill.Card("q4", "4"),
            flashdrill.Card("q5", "5")])
        self.assertNotIn("2.0", built["options"])
        self.assertEqual(len(built["options"]), 4)

    def test_containing_answer_not_distractor(self):
        built = _mc(flashdrill.Card("法國首都", "Paris"), [
            flashdrill.Card("q2", "Paris, France"),
            flashdrill.Card("q3", "London"),
            flashdrill.Card("q4", "Rome"),
            flashdrill.Card("q5", "Berlin")])
        self.assertNotIn("Paris, France", built["options"])
        built = _mc(flashdrill.Card("法國首都", "巴黎"), [
            flashdrill.Card("q2", "巴黎鐵塔"),
            flashdrill.Card("q3", "倫敦"),
            flashdrill.Card("q4", "東京"),
            flashdrill.Card("q5", "羅馬")])
        self.assertNotIn("巴黎鐵塔", built["options"])
        # "apple" inside "pineapple" is a different word.
        built = _mc(flashdrill.Card("水果", "apple"), [
            flashdrill.Card("q2", "pineapple"),
            flashdrill.Card("q3", "banana"),
            flashdrill.Card("q4", "grape")])
        self.assertIn("pineapple", built["options"])

    def test_too_few_says_reason_and_next_step(self):
        for text in (JS, APP):
            self.assertIn("需要至少兩張答案不一樣的卡", text)
            self.assertIn("照片答案要先補上文字意思", text)
            self.assertIn("at least two cards with different "
                          "answers", text)
            self.assertIn("photo answers need a written "
                          "meaning first", text)
            self.assertIn("略過 {n} 張無法產生選項的卡", text)
        # Desktop filters buildable cards like mobile instead
        # of probing only the first card.
        self.assertIn("flashdrill.mc_buildable_cards(", APP)
        self.assertIn("cards_override=eligible", APP)
        # Rhythm unchanged.
        self.assertEqual(flashdrill.mc_feedback_delay_ms(True),
                         900)
        self.assertEqual(flashdrill.mc_feedback_delay_ms(False),
                         1200)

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
