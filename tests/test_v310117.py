"""v3.10.384: search folding (full-width / accents / casefold).

Measured on v3.10.116: a full-width query (ａｐｐｌｅ, IME left
in full-width mode) and a decomposed-accent query (cafe +
combining acute vs a composed café card) found nothing on
desktop or mobile, and mobile toLowerCase missed strasse vs
straße and Greek final-sigma variants desktop casefold
matched.  Both ends now fold NFC + full-width ASCII +
casefold (mobile adds the ß/ς/ligature expansions); not NFKC,
so "1" still does not match ① and "m2" does not match ㎡.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = [f.Card(question="apple 蘋果", answer="a fruit"),
         f.Card(question="café", answer="coffee"),
         f.Card(question="straße", answer="street"),
         f.Card(question="Σίσυφος", answer="Sisyphus"),
         f.Card(question="① ㎡", answer="symbols")]
def found(query):
    return [c.question for c in f.search_cards(CARDS, query)]
class SearchFoldTests(unittest.TestCase):
    def test_fullwidth_query(self):
        self.assertEqual(found("ａｐｐｌｅ"), ["apple 蘋果"])
        self.assertEqual(found("ＡＰＰＬＥ"), ["apple 蘋果"])
    def test_fullwidth_card_halfwidth_query(self):
        cards = [f.Card(question="ａｐｐｌｅ", answer="x")]
        self.assertEqual(len(f.search_cards(cards, "apple")), 1)
    def test_decomposed_accent(self):
        self.assertEqual(found("café"), ["café"])
        self.assertEqual(found("café"), ["café"])
    def test_casefold_expansions(self):
        self.assertEqual(found("strasse"), ["straße"])
        self.assertEqual(found("σίσυφοσ"), ["Σίσυφος"])
    def test_no_nfkc_false_positives(self):
        self.assertEqual(found("1"), [])
        self.assertEqual(found("m2"), [])
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function searchFold", js)
        self.assertIn('replace(/ß/g, "ss")', js)
        self.assertIn("searchFold(String(query", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
