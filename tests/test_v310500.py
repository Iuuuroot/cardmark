"""v3.10.500: performance re-checked, big decks stay smooth.

The star/hint look-alike fold ran three regex passes over
every field name of every record in aggregate/load scans
(20,000 records: star scan ~64ms phone / ~188ms desktop,
aggregate ~45ms).  A first-letter prefilter rejects
ordinary fields at once; semantics are unchanged.  Photo
speech stripped its image after cleaning the whole data
URI; it strips first now, rows cache per card, and the
occlusion regex is skipped when no cover can exist.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310500Performance(unittest.TestCase):
    def test_star_semantics_unchanged(self):
        self.assertTrue(f._record_favorite({"favorite": True}))
        self.assertTrue(f._record_favorite({"favourite": 1}))
        self.assertTrue(f._record_favorite({" Favorite ": "ｔｒｕｅ"}))
        self.assertTrue(f._record_favorite({"ｓｔａｒ": "yes"}))
        self.assertTrue(f._record_favorite({"​starred": True}))
        self.assertFalse(f._record_favorite({"starred": "false"}))
        self.assertFalse(f._record_favorite(
            {"right": 3, "wrong": 1, "due": "2026-12-31",
             "suspended": True, "fsrs_stability": 9}))
        self.assertFalse(f._record_favorite({}))
        self.assertFalse(f._record_favorite(None))
        self.assertFalse(f._record_favorite({"favorite": False,
                                             "star": 0}))

    def test_hint_semantics_unchanged(self):
        self.assertEqual(f._card_hint({"hint": "h"}), "h")
        self.assertEqual(f._card_hint({" Hint ": "h"}), "h")
        self.assertEqual(f._card_hint({"例句": "h"}), "h")
        self.assertEqual(f._card_hint({"EXAMPLE": "e"}), "e")
        self.assertEqual(
            f._card_hint({"q": "x", "a": "y", "tags": []}), "")
        self.assertEqual(
            f._card_hint({"hint": "keep", "提示": "drop"}), "keep")
        self.assertEqual(
            f._card_hint({"hint": " ", "例句": "h"}), "h")

    def test_speech_and_occlusion_semantics(self):
        self.assertEqual(
            f.speech_text("![cat](a.jpg) **What** is {{this}}?"),
            "What is this?")
        self.assertEqual(f.speech_text("plain  text"), "plain text")
        self.assertEqual(f.strip_occlusions("  hi  "), "hi")
        self.assertEqual(
            f.strip_occlusions("a {{occ:1,2,3,4:x}} b"), "a  b")
        self.assertEqual(f.parse_occlusions("no cover"), [])
        self.assertEqual(
            len(f.parse_occlusions("{{occ:1,2,3,4:x}}")), 1)
        plain, syntax = f.extract_occlusions("plain")
        self.assertEqual((plain, syntax), ("plain", []))

    def test_prefilter_wiring_both_sides(self):
        js = read("mobile", "app.js")
        self.assertIn("const FAVORITE_KEYS = new Set(", js)
        self.assertIn("const _resultRowCache = new WeakMap();", js)
        self.assertIn("const rowSpeech = cardSpeech(card);", js)
        # Speech strips the image before the unsafe pass.
        speech = js[js.index("function speechText"):]
        speech = speech[:speech.index("function resultRowText")]
        self.assertLess(
            speech.index("stripImages(stripOcclusions(raw))"),
            speech.index("DISPLAY_UNSAFE_RE"))
        py = read("flashdrill.py")
        self.assertIn('key[0] not in "fFsSiI"', py)
        self.assertIn('key[0] not in "hHeEsS"', py)
        self.assertIn('if "{{" not in raw:', py)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)


if __name__ == "__main__":
    unittest.main()
