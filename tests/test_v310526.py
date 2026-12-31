"""Quick search re-checked, every row findable by its
own words.

Searching 今日 / 錯題 / 收藏 / 洗牌 found nothing though
the today card and mode sheet are right there, and
camera / album / draw a card, the Gemini key row, deck
cover, daily goal / FSRS scheduler and the damaged-data
recovery row were missing from quick search too — 拍照
found only the generic image row and Gemini / 繪製 /
封面 / 每日目標 found nothing.  A deck row was its slot,
not the deck: rows keyed by index pointed at the next
deck after another tab deleted or reordered decks, and
running the current deck restarted the session the deck
sheet leaves alone.  The theme entry also still read
主題 instead of the 更多主題 that was asked for.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class QuickSearch526(unittest.TestCase):
    def test_practice_entries_findable(self):
        js = read("mobile", "app.js")
        catalog = js.split("function paletteCatalog()")[1]
        catalog = catalog.split(
            "function syncPaletteSelection")[0]
        for row in ('"today", "todayTitle"',
                    '"starred", "starredPractice"',
                    '"mistakes", "mistakesPractice"',
                    '"shuffle", "shuffle"'):
            self.assertIn(row, catalog)
        # Today runs the start itself: its button is
        # disabled when empty, a click would close the
        # palette silently instead of saying so.
        self.assertIn("() => startToday()", catalog)
        self.assertNotIn('$("today-start").click()', catalog)
        for target in ("starred-practice",
                       "mistakes-practice", "shuffle"):
            self.assertIn('$("%s").click()' % target, catalog)

    def test_more_and_image_rows_findable(self):
        js = read("mobile", "app.js")
        catalog = js.split("function paletteCatalog()")[1]
        catalog = catalog.split(
            "function syncPaletteSelection")[0]
        for target in ("camera-file", "album-file",
                       "draw-open", "today-cover",
                       "goal-edit", "recovery-open"):
            self.assertIn('$("%s")' % target, catalog)
        # Gemini key row opens More and focuses the key.
        self.assertIn('["gemini-key", t("geminiKey")', catalog)
        self.assertIn("openMoreSheet();", catalog)
        self.assertIn('$("gemini-key").focus(', catalog)
        # Recovery mirrors More: only while data is held.
        self.assertIn('if (!$("recovery-open").hidden)',
                      catalog)

    def test_deck_row_is_the_deck_not_its_slot(self):
        js = read("mobile", "app.js")
        catalog = js.split("function paletteCatalog()")[1]
        catalog = catalog.split(
            "function syncPaletteSelection")[0]
        self.assertIn('id: "deck:" + (deck.id || i)', catalog)
        self.assertNotIn('id: "deck:" + i,', catalog)
        self.assertIn("d.id === deck.id", catalog)
        self.assertIn('t("deckCurrent")', catalog)
        self.assertIn(
            "target === state.activeDeck && !folderPractice",
            catalog)

    def test_theme_entry_reads_more_themes(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        app = read("flashdrill_app.py")
        self.assertIn('themeMore: "更多主題"', js)
        self.assertIn('themeMore: "More themes"', js)
        self.assertIn(
            '<span data-i18n="themeMore">更多主題</span>', html)
        # Theme sheet title stays 主題.
        self.assertIn(
            '<h2 data-i18n="themeTitle">主題</h2>', html)
        self.assertIn('"theme_more": "更多主題"', app)
        self.assertIn('"theme_more": "More themes"', app)
        self.assertIn(
            '("theme_more", "theme", '
            'self._open_theme_picker)', app)

    def test_mobile_mirror_via_node(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("assert");
const pal = [
  { id: "mode:today", label: "今日推薦", hint: "練習模式",
    keywords: "mode 模式 today picks start 今日 今日推薦" },
  { id: "feature:camera", label: "拍照", hint: "功能",
    keywords: "feature 功能 camera photo 拍照 相機 照片" },
  { id: "feature:image", label: "圖片", hint: "功能",
    keywords: "feature 功能 image photo camera 圖片 照片 拍照" },
  { id: "feature:theme-pick", label: "更多主題", hint: "功能",
    keywords: "feature 功能 theme more themes 主題 更多主題" }];
const ids = (q) => m.paletteFilter(pal, q).map((i) => i.id);
assert.equal(ids("今日")[0], "mode:today");
assert.equal(ids("拍照")[0], "feature:camera");
assert.deepEqual(ids("更多主題"), ["feature:theme-pick"]);
assert.deepEqual(ids("more themes"), ["feature:theme-pick"]);
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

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
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
