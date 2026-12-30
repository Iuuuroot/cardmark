"""v3.10.384 resume/suspend/TF/dictation fixes."""
import unittest
import flashdrill as f

class T(unittest.TestCase):
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
    def test_negated_only(self):
        self.assertEqual(f._false_statement("不是"), "是")
        self.assertEqual(f._false_statement("不是。"), "是")

if __name__ == "__main__":
    unittest.main()
