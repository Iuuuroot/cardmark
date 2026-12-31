"""v3.10.384: casefold completeness (search + answers).

JS toLowerCase lacks Python casefold() expansions: mobile
search missed µ-law for μ-law, and normalizeChoice never
folded ß, so MC could offer straße and strasse as two
different options and duplicateQuestions missed the pair.
caseFoldExtra is now shared by searchFold/normalizeChoice.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CasefoldTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f.normalize_answer("straße"), "strasse")
        # v3.10.460: hyphens join in search fold.
        # v3.10.596: mu reads as its typed name.
        self.assertEqual(f._search_fold("µ-law"), "mulaw")
        self.assertEqual(f._search_fold("μ-law"), "mulaw")
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function caseFoldExtra", js)
        # v3.10.514: look-alike fold sits between.
        self.assertIn(
            "caseFoldExtra(foldLookalikes(speechText(text)",
            js)
        for pair in ("µ", "ſ", "ϕ", "և"):
            self.assertIn(pair, js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
