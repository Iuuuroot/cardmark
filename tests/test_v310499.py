"""v3.10.499: screen reader re-checked, what you hear is what
is on screen.

A search result for a photo-answer card printed the photo's
whole data URI into the row; a photo card's image carried no
alt text so that side said nothing; the stats heatmap
announced only its name and no numbers; right/wrong and
matched were colour only when browsing back; the same toast
shown again was never re-announced.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310499ScreenReader(unittest.TestCase):
    def test_search_rows_plain_both_sides(self):
        js = read("mobile", "app.js")
        self.assertIn("function resultRowText(card)", js)
        self.assertIn("resultRowText,", js)
        self.assertIn("div.textContent = resultRowText(card);", js)
        # The old question-only image swap is gone.
        self.assertNotIn("card.a.replace(/\\n/g", js)

    def test_photo_alt_fallback(self):
        js = read("mobile", "app.js")
        self.assertIn('altRaw.trim() ? altRaw : "照片 / photo"', js)

    def test_heatmap_summarised_in_words(self):
        js = read("mobile", "app.js")
        self.assertIn("function heatmapSummary(heatmap)", js)
        self.assertIn("heatmapSummary,", js)
        self.assertIn(
            't("heatmapSummary", heatmapSummary(data.heatmap))', js)
        # No generic i18n label overwriting the summary.
        html = read("mobile", "index.html")
        self.assertNotIn(
            'id="heatmap" class="heatmap" role="img" data-i18n-aria',
            html)
        # Week/forecast columns name date + count as one fact.
        self.assertGreaterEqual(
            js.count('col.setAttribute("aria-label", col.title);'), 2)
        for key in ("heatmapSummary", "mcOptionRight",
                    "mcOptionPicked", "matchTileMatched"):
            self.assertEqual(js.count(key + ":"), 2, key)

    def test_result_state_in_names(self):
        js = read("mobile", "app.js")
        self.assertIn('t("mcOptionRight")', js)
        self.assertIn('t("mcOptionPicked")', js)
        self.assertIn('t("matchTileMatched")', js)

    def test_repeat_toast_reannounces(self):
        js = read("mobile", "app.js")
        block = js.split("function showToastNow")[1]
        block = block.split("function announce")[0]
        self.assertIn("el.firstChild.nodeValue === msg", block)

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
