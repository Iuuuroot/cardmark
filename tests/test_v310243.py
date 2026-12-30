"""v3.10.384: cloze answers do not leak in questions."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ClozeLeakTests(unittest.TestCase):
    def test_text_split_masks_bold(self):
        cards, _ = f.text_to_cards("化學式是 **H2O**")
        self.assertEqual(len(cards), 1)
        self.assertNotIn("H2O", cards[0].question)
        self.assertIn("[...]", cards[0].question)
        self.assertEqual(cards[0].answer, "H2O")
    def test_mobile_masks(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('() => "[...]");', js)
        self.assertIn("Mask typed {{cloze}}", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
