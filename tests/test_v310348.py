"""v3.10.384 typed near-miss per-variant threshold."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_short_variant_does_not_mask_near(self):
        got = f.check_typed_answer("abcdefgh", "abcdefghij; ab")
        self.assertEqual(got["result"], "near")
        self.assertEqual(got["distance"], 2)
    def test_far_stays_wrong(self):
        self.assertEqual(
            f.check_typed_answer("xyz", "abcdefghij; ab")["result"],
            "wrong")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
