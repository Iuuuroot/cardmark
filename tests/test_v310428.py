"""v3.10.428: search in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()

CARDS = [
    flashdrill.Card(
        "![cat](data:image/png;base64,AAAA) "
        "{{occ:10,20,30,40:heart}}",
        "心臟", tags=["body"]),
    flashdrill.Card("The capital is {{c1::Paris::city}}",
                    "Paris"),
    flashdrill.Card("[Apple](https://example.com/secretpath)",
                    "蘋果"),
    flashdrill.Card("apple", "蘋果"),
    flashdrill.Card("3.14 don't 12:30 C++", "x"),
]


def found(query):
    return len(flashdrill.search_cards(CARDS, query))


class SearchPlainWords(unittest.TestCase):
    def test_invisible_syntax_never_matches(self):
        # Cover coordinates / cloze marker / link URL are not
        # words on the card; their labels and answers are.
        self.assertEqual(found("occ"), 0)
        self.assertEqual(found("10,20"), 0)
        self.assertEqual(found("heart"), 1)
        self.assertEqual(found("心臟"), 1)
        self.assertEqual(found("c1"), 0)
        self.assertEqual(found("Paris"), 1)
        self.assertEqual(found("city"), 1)
        self.assertEqual(found("secretpath"), 0)
        self.assertEqual(found("Apple"), 2)
        # Mobile mirror keeps the same visible-words rule.
        self.assertIn("function searchText(text)", JS)
        self.assertIn("searchText(c.q)", JS)

    def test_edge_punctuation_trimmed(self):
        self.assertEqual(found("apple,"), 2)
        self.assertEqual(found("「apple」"), 2)
        self.assertEqual(found("(apple)"), 2)
        self.assertEqual(found("#body,"), 1)
        # Internal punctuation and #/+ keep their meaning.
        self.assertEqual(found("3.14"), 1)
        self.assertEqual(found("don't"), 1)
        self.assertEqual(found("12:30"), 1)
        self.assertEqual(found("c++"), 1)
        # Punctuation alone is a search that finds nothing,
        # not browse-everything; empty still browses.
        self.assertEqual(found("!!!"), 0)
        self.assertEqual(found(""), len(CARDS))
        self.assertIn("function searchTokens(query)", JS)
        self.assertIn("searchTokens(String(query", JS)

    def test_quick_search_bilingual_and_escape(self):
        # Quick-search rows answer to both languages.
        for words in ("export markdown 匯出",
                      "statistics stats 統計",
                      "multiple choice quiz 選擇題",
                      "theme dark light 主題 深色 淺色"):
            self.assertIn(words, JS)
        # First Escape clears the quick search, like the
        # card browser; the empty message promises that.
        palette_keys = JS.split(
            '$("palette-input").addEventListener("keydown"')[1]
        self.assertIn("e.target.value = \"\"", palette_keys)
        self.assertIn("清掉搜尋看全部", JS)
        self.assertIn("clear the search to see everything", JS)
        self.assertIn("清掉搜尋看全部", APP)
        self.assertIn("clear the search to see everything", APP)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
