"""v3.10.384 share parity."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_single_side(self):
        self.assertIn("if (!fields.question.trim() || !fields.answer.trim())",JS)
        self.assertNotIn("data.cards.slice(0, SHARE_MAX_CARDS)",JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
