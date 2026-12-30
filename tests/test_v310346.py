"""v3.10.384 Quizlet semicolon separator detection."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_semicolon_single_line(self):
        self.assertEqual(
            f.detect_quizlet_separators("apple\t蘋果;banana\t香蕉"),
            {"term": "tab", "card": ";"})
    def test_semicolon_in_answer_stays_newline(self):
        self.assertEqual(
            f.detect_quizlet_separators(
                "apple\t蘋果; 紅色\nbanana\t香蕉")["card"],
            "newline")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
