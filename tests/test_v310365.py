"""v3.10.384 paste auto-split keeps hint/tags/cloze/continuation."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_hint_tags_kept_no_fake_card(self):
        cards, skipped = f.text_to_cards(
            "Q: Capital?\nA: Paris\nHint: Europe\n"
            "Tags: geo europe")
        self.assertEqual(skipped, 0)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].hint, "Europe")
        self.assertEqual(cards[0].tags, ["europe", "geo"])
    def test_continuation_and_chinese_markers(self):
        cards, _ = f.text_to_cards(
            "Q: line1\nline2\nA: ans1\nans2\nHint: h1\nh2")
        self.assertEqual(cards[0].question, "line1\nline2")
        self.assertEqual(cards[0].answer, "ans1\nans2")
        self.assertEqual(cards[0].hint, "h1\nh2")
        cards, _ = f.text_to_cards(
            "題目：蘋果\n答案：apple\n提示：水果\n標籤：食物")
        self.assertEqual((cards[0].hint, cards[0].tags),
                         ("水果", ["食物"]))
    def test_bold_is_cloze(self):
        cards, _ = f.text_to_cards("法國首都是 **巴黎**。")
        self.assertTrue(cards[0].cloze)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
