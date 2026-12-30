"""v3.10.401: first-run guide + create your own deck (mobile).

A brand-new user only had the sample deck and no way to
make their own, so their first cards landed inside the
sample (desktop already separates own cards from the
built-in examples).  Now: a first-run card (sample only,
no records, dismissal remembered on-device), a New deck
row under More + command palette, blank/duplicate names
refused, and the last-deck message explains the next step.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310401FirstRun(unittest.TestCase):
    def test_create_deck_helper_and_wiring(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        self.assertIn("function createDeck(decks, name)", js)
        self.assertIn("function isFirstRunSample(state)", js)
        for btn in ("new-deck", "first-run-create",
                    "first-run-practice"):
            self.assertIn(f'id="{btn}"', html)
            self.assertIn(f'$("{btn}").addEventListener', js)
        self.assertIn('id="first-run"', html)
        self.assertIn("cardmark.firstRun.v1", js)
        # Palette + assessment lock cover the new row too.
        self.assertIn('"new-deck", "rename-deck"', js)
        self.assertIn('["new-deck", t("newDeck")', js)

    def test_plain_words_both_languages(self):
        js = read("mobile", "app.js")
        for needle in ("第一次使用？先這樣開始",
                       "新增自己的牌組", "先練範例",
                       "自己的卡就不會混進範例裡",
                       "先到「更多」新增一副自己的牌組",
                       "First time here? Start like this",
                       "Create my deck",
                       "Practise the sample",
                       "create your own deck under More first"):
            self.assertIn(needle, js)

    def test_guide_css_roomy(self):
        css = read("mobile", "style.css")
        self.assertIn("v3.10.401 first-run guide", css)
        self.assertIn(".first-run-actions .pill{min-height:44px}",
                      css)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v, read("package.json"))
        self.assertIn('version = "%s"' % v, read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v, read("mobile", "sw.js"))
        self.assertIn('app_version: "%s"' % v,
                      read("mobile", "app.js"))
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn("- **v%s —" % v, top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
