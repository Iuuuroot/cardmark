"""v3.10.384 custom Anki #columns field names."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_word_meaning_example(self):
        cards, warn = f.parse_import_text(
            "#separator:tab\n#columns:Word\tMeaning\tExample\n"
            "apple\t蘋果\tI eat an apple.\n", "txt")
        self.assertEqual(len(cards), 1)
        self.assertEqual((cards[0].question, cards[0].answer),
                         ("apple", "蘋果"))
        self.assertEqual(cards[0].hint, "I eat an apple.")
    def test_unknown_names_positional(self):
        cards, _ = f.parse_import_text(
            "#separator:tab\n#columns:Foo\tBar\tBaz\nx\ty\tz\n", "txt")
        self.assertEqual((cards[0].question, cards[0].answer,
                          cards[0].hint), ("x", "y", "z"))
    def test_metadata_column_not_hint(self):
        cards, _ = f.parse_import_text(
            "#separator:tab\n#columns:Deck\tFront\tBack\n"
            "D1\tq1\ta1\n", "txt")
        self.assertEqual(cards[0].hint, "")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
