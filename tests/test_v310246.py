"""v3.10.384: desktop hint template not mangled."""
import unittest
import flashdrill as f
class HintTests(unittest.TestCase):
    def test_short_answers(self):
        for ans, frag in [("a", "1 characters"), ("字", "共 1 字"),
                          ("characters", "10 characters")]:
            card = f.Card(question="q", answer=ans)
            self.assertIn(frag, f.hint_for(card, language="zh" if ans == "字" else "en"))
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
