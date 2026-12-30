"""v3.10.472: tags re-checked, look-same tags are one tag.

café typed composed vs decomposed, a tag carrying an
invisible zero-width character, full-width ＭＡＴＨ, and
straße/STRASSE used to make two indistinguishable tags:
the tag list showed both, counts split, and filtering by
one missed cards carrying the other.  Inline harvest also
mangled the question: a full-width ＃ never harvested,
#cafe + combining accent left the accent orphaned in the
question, and #node.js / #c++ left ".js" / "++" behind.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class LookSameOneTag(unittest.TestCase):
    def test_parse_input_dedupes_lookalikes(self):
        self.assertEqual(
            f.parse_tag_input(
                "café cafe\u0301 數學 數\u200b學 "
                "straße STRASSE ＭＡＴＨ math"),
            ["café", "math", "strasse", "數學"])

    def test_real_punctuation_still_distinguishes(self):
        self.assertEqual(
            f.parse_tag_input("node.js c++ a+b math"),
            ["a+b", "c++", "math", "node.js"])

    def test_trailing_dash_slash_not_part_of_tag(self):
        self.assertEqual(f.parse_tag_input("#math- #a/b/"),
                         ["a/b", "math"])

    def test_filter_matches_old_stored_spelling(self):
        cards = [f.Card("q1", "a", tags=["cafe\u0301"]),
                 f.Card("q2", "a", tags=["數\u200b學"]),
                 f.Card("q3", "a", tags=["ＭＡＴＨ"])]
        for wanted, hit in (("café", "q1"), ("數學", "q2"),
                            ("math", "q3")):
            got = f.filter_cards(cards, {}, tags=[wanted])
            self.assertEqual([c.question for c in got], [hit])

    def test_write_and_import_canonical(self):
        self.assertEqual(
            f._clean_write_tags(["cafe\u0301", "café", "ＭＡＴＨ"]),
            ["café", "math"])
        self.assertEqual(
            f._parse_import_tags("café;cafe\u0301 ＭＡＴＨ"),
            ["café", "math"])


class InlineHarvestWhole(unittest.TestCase):
    def test_fullwidth_hash_harvests(self):
        self.assertEqual(f._extract_tags("q ＃數學 end"),
                         ("q end", ["數學"]))

    def test_combining_accent_stays_with_letter(self):
        self.assertEqual(f._extract_tags("q #cafe\u0301 end"),
                         ("q end", ["café"]))

    def test_dot_and_plus_tags_whole(self):
        self.assertEqual(
            f._extract_tags("q #node.js #c++ end"),
            ("q end", ["node.js", "c++"]))

    def test_sentence_dot_and_issue_number_stay(self):
        cleaned, tags = f._extract_tags(
            "I like #math. See #123.")
        self.assertEqual(tags, ["math"])
        self.assertIn("#123", cleaned)

    def test_mobile_mirror(self):
        self.assertIn("function cleanTagName(tag)", JS)
        self.assertIn("v3.10.472: mirror of core _clean_tag_name",
                      JS)

    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
