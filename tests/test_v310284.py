"""v3.10.384 Anki directives."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_directives(self):
        txt=("#separator:tab\n#html:true\n#notetype column:1\n"
             "#deck column:2\n#tags column:5\n"
             "Basic\tMyDeck\tQuestion\tAnswer\ttag1 tag2\n")
        cards,_=f.parse_import_text(txt,"txt")
        self.assertEqual((cards[0].question,cards[0].answer),("Question","Answer"))
        self.assertEqual(cards[0].tags,["tag1","tag2"])
        cards,_=f.parse_import_text("#html:false\n<b>x</b> &amp;\tA\n","txt")
        self.assertEqual(cards[0].question,"<b>x</b> &amp;")
        cards,_=f.parse_import_text("#tags:g1 g2\nQ\tA\n","txt")
        self.assertEqual(cards[0].tags,["g1","g2"])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
