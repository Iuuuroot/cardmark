"""v3.10.443: tags / starred cards in plain words.

Tags typed with full-width separators (數學，英文) stayed
one glued tag: search found it by substring, the tag
filter matched nothing.  Bulk star/tag also counted
already-done cards as newly done.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310443Tags(unittest.TestCase):
    def test_fullwidth_separators_split(self):
        self.assertEqual(f.parse_tag_input("數學，英文"),
                         ["數學", "英文"])
        self.assertEqual(f.parse_tag_input("數學、英文；生物|化學"),
                         ["化學", "數學", "生物", "英文"])
        self.assertEqual(f.parse_tag_input("#cat, cute"),
                         ["cat", "cute"])
        # The glued tag now filters as typed.
        cards, _ = f.parse_text(
            "Q: q\nA: a\nTags: 數學，英文\n", "t.md")
        self.assertEqual(
            len(f.filter_cards(cards, {}, tags=["數學"])), 1)
        self.assertEqual(
            len(f.filter_cards(cards, {}, tags=["英文"])), 1)

    def test_sentence_punctuation_trimmed_inner_kept(self):
        self.assertEqual(f.parse_tag_input("＃數學。 #英文！"),
                         ["數學", "英文"])
        self.assertEqual(f.parse_tag_input("「數學」 (#英文)。"),
                         ["數學", "英文"])
        self.assertEqual(f.parse_tag_input("c++ node.js"),
                         ["c++", "node.js"])
        self.assertEqual(f.parse_tag_input("##Math math"),
                         ["math"])
        self.assertEqual(f.parse_tag_input("# 。"), [])
        self.assertEqual(f.parse_tag_input(None), [])

    def test_desktop_delegates_and_bulk_counts_new_only(self):
        app = read("flashdrill_app.py")
        self.assertIn("return flashdrill.parse_tag_input(text)",
                      app)
        self.assertIn('"bulk_fav_already"', app)
        self.assertIn('"bulk_tag_already"', app)
        self.assertIn("選的卡都已經收藏了", app)
        self.assertIn("選的卡都已經有這些標籤了", app)
        i = app.index("def bulk_favorite(self")
        self.assertIn("newly", app[i:i + 700])

    def test_mobile_mirror_and_honest_counts(self):
        js = read("mobile", "app.js")
        i = js.index("function parseTagInput(")
        block = js[i:i + 700]
        self.assertIn("，、；｜", block)
        self.assertIn("parseTagInput, tagList, cardTagList", js)
        self.assertIn('parseTagInput($("f-tags").value)', js)
        self.assertIn('parseTagInput($("browser-tag").value)',
                      js)
        self.assertIn('t("bulkFavAlready")', js)
        self.assertIn('t("bulkTagAlready")', js)
        self.assertIn("空格或逗號分隔", js)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
