"""v3.10.384: question-sort order parity (codepoint).

Desktop sort_cards sorts normalized questions by codepoint;
mobile used localeCompare, filing Ära/éclair under a/e while
desktop puts them after z — same deck, different browse
order per end. Mobile now compares codepoints (verified
against desktop on a mixed-script deck via node).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class QuestionSortTests(unittest.TestCase):
    def test_desktop_reference(self):
        qs = ["éclair", "egg", "zebra", "Ära", "apple"]
        cards = [f.Card(question=q, answer="x") for q in qs]
        got = [c.question for c in f.sort_cards(cards, {}, "question")]
        self.assertEqual(got, ["apple", "egg", "zebra", "Ära", "éclair"])
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index('const cmp = sort === "question"')
        self.assertIn("a[2] < b[2] ? -1", js[i:i + 400])
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
