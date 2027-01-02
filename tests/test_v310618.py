"""v3.10.618: Gemini photo cards, fuller.

OCR + split q/a + cloze + example + pronunciation +
distractors + tags fold into normal card fields, and
cards already in the deck or repeated in the batch are
dropped.  One-tap link / encrypted key / local OCR
fallback from v617 stay.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as a

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROWS = [{
    "q": "apple", "a": "蘋果",
    "cloze": "I eat an {{apple}} a day.",
    "example": "蘋果很好吃", "pronunciation": "/ˈæp.əl/",
    "distractors": ["香蕉", "蘋果", "梨子", "香蕉"],
    "hint": "一種水果", "tags": ["食物"],
}, {"q": "Apple", "a": "蘋果"},
   {"q": "banana", "a": "香蕉"}]


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class FullerCardsTest(unittest.TestCase):
    def test_enrichment_folds_into_normal_card(self):
        cards = a.parse_gemini_cards(
            json.dumps(ROWS, ensure_ascii=False),
            existing=[{"q": "banana", "a": "香蕉"}])
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual(
            card["q"], "I eat an {{apple}} a day.")
        self.assertEqual(card["a"], "蘋果")
        self.assertIn("發音 /ˈæp.əl/", card["hint"])
        self.assertIn("例句：____很好吃", card["hint"])
        self.assertIn("容易混淆：香蕉、梨子", card["hint"])
        self.assertNotIn("蘋果", card["hint"])
        self.assertEqual(card["tags"], ["食物"])

    def test_dedupe_against_deck_and_batch(self):
        text = json.dumps(ROWS, ensure_ascii=False)
        self.assertEqual(
            len(a.parse_gemini_cards(text)), 2)
        self.assertEqual(len(a.parse_gemini_cards(
            text, existing=[{"q": "apple", "a": "蘋果"}])), 1)

    def test_blank_cloze_and_aliases(self):
        cards = a.parse_gemini_cards(json.dumps([{
            "q": "water", "a": "水",
            "挖空": "I drink 水 every day ____.",
            "例句": "水很重要", "音標": "/ˈwɔːtər/",
            "干擾選項": "茶、咖啡"}], ensure_ascii=False))
        self.assertEqual(len(cards), 1)
        self.assertNotIn("水", cards[0]["q"].replace(
            "____", ""))
        self.assertIn("發音 /ˈwɔːtər/", cards[0]["hint"])
        self.assertIn("容易混淆：茶、咖啡", cards[0]["hint"])

    def test_prompt_asks_for_everything(self):
        for word in ("OCR", "cloze", "example",
                     "pronunciation", "distractors",
                     "tags", "不要重複"):
            self.assertIn(word, a.GEMINI_PROMPT)
        js = read("mobile", "app.js")
        self.assertIn("GEMINI_PROMPT", js)
        self.assertIn("existingDeck.cards", js)
        self.assertNotIn("fallbackLocal", js)  # v701 removed

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn("mobile v3.10.618", result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.613 —", text)


if __name__ == "__main__":
    unittest.main()
