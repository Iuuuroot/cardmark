"""v3.10.384 fence/bool."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_unclosed(self):
        cards=[f.Card("q","```js\ncode"),f.Card("q2","a2")]
        back,_=f.parse_text(f.cards_to_deck_text(cards))
        self.assertEqual(len(back),2)
    def test_src(self):
        # v3.10.505: cloze read via aliasField (Cloze too)
        self.assertIn("card.cloze = cleanBool(clozeFound[1])",pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
