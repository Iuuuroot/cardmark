"""v3.10.62: paste-text auto-split into cards."""
import unittest

import flashdrill as f


class TextToCardsTests(unittest.TestCase):
    def test_mixed_formats(self):
        cards, skipped = f.text_to_cards(
            "apple - 蘋果\nbanana：香蕉\n法國首都是 **巴黎**。\n"
            "隨便一行\nQ: 水的化學式?\nA: H2O\napple - 蘋果")
        answers = {c.question: c.answer for c in cards}
        self.assertEqual(answers["apple"], "蘋果")
        self.assertEqual(answers["banana"], "香蕉")
        self.assertEqual(answers["法國首都是 {{巴黎}}。"], "巴黎")
        self.assertEqual(answers["水的化學式?"], "H2O")
        self.assertEqual(len(cards), 4)
        self.assertEqual(skipped, 2)  # junk line + duplicate

    def test_tab_and_list_markers(self):
        cards, skipped = f.text_to_cards(
            "- cat\t貓\n1. dog - 狗\n")
        self.assertEqual([c.answer for c in cards], ["貓", "狗"])
        self.assertEqual(skipped, 0)

    def test_empty(self):
        self.assertEqual(f.text_to_cards(""), ([], 0))
        self.assertEqual(f.text_to_cards("\n\n"), ([], 0))


if __name__ == "__main__":
    unittest.main()
