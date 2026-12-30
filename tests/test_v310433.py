"""v3.10.433: deck management in plain words.

A folder name typed with double spaces was stored as-is on
the phone, looked identical to the single-space folder, yet
slipped past the duplicate check.  Folder names now collapse
whitespace everywhere.  A name over 60 characters was
silently cut to 60 on save; it is now refused plainly.
Delete confirmations say what really happens (deck cards
and photos go, cannot be undone, progress kept; a folder
only ungroups its N decks), and renaming says only the
name changes.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310433DeckManagement(unittest.TestCase):
    def test_folder_name_too_long_refused(self):
        self.assertEqual(
            f.folder_name_problem([], "x" * 61), "too_long")
        self.assertIsNone(f.folder_name_problem([], "x" * 60))
        # Whitespace collapses before measuring.
        self.assertIsNone(f.folder_name_problem(
            [], "英  文" + " " * 80))
        self.assertEqual(
            f.folder_name_problem([], "  "), "blank")
        folders, folder = f.create_folder([], "英文 單字")
        self.assertEqual(
            f.folder_name_problem(folders, "英文  單字"),
            "duplicate")
        # Healing stored folders still truncates, unchanged.
        healed = f.clean_folders([{"name": "x" * 80}])
        self.assertEqual(len(healed[0]["name"]), 60)

    def test_mobile_normalizes_folder_names(self):
        js = read("mobile", "app.js")
        # clean/create/rename all collapse whitespace and
        # clip to 60 characters (code points, v3.10.485 —
        # UTF-16 slice cut emoji names short / mid-emoji).
        self.assertGreaterEqual(
            js.count('.replace(/\\s+/g, " ").trim()]'
                     '.slice(0, 60).join("")'),
            3)
        self.assertIn(
            'if ([...next].length > 60) return "too_long";',
            js)
        self.assertIn('"folderNameTooLong"', js)
        # v3.10.485: no maxlength — it silently cut pasted
        # names (emoji at 30) instead of explaining.
        html = read("mobile", "index.html")
        self.assertIn('id="folder-name" type="text" '
                      'autocomplete="off"', html)
        self.assertIn('id="folder-edit-name" rows="2" '
                      'autocomplete="off"', html)
        self.assertNotIn('maxlength="60"', html)

    def test_plain_confirmations_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        html = read("mobile", "index.html")
        for needle in (
                "卡片會一起刪掉、不能復原（照片卡的照片也一樣）",
                "想救回卡片，先匯出備份再刪",
                "裡面 {n} 副牌組只是不再歸在一起",
                "牌組與學習進度會保留；資料夾本身刪掉不能復原",
                "資料夾名稱太長 — 最多 60 個字",
                "The cards go too and cannot be undone",
                "Its {n} decks just stop being grouped together",
                "Folder name is too long — 60 characters "
                "at most"):
            self.assertIn(needle, js)
        for needle in (
                "裡面 {n} 副牌組只是不再歸在一起",
                "資料夾名稱太長 — 最多 60 個字",
                "Its {n} decks just stop being grouped together",
                "Folder name is too long — 60 characters "
                "at most",
                '"folder_name_too_long"',
                'n=summary["deck_count"]'):
            self.assertIn(needle, app)
        self.assertIn("n: summary.deckCount", js)
        # Rename hint: only the name changes.
        self.assertIn(
            "只改名字 — 卡片、學習進度和資料夾都不會變。", js)
        self.assertIn(
            "Only the name changes — cards, progress and "
            "folders stay as they are.", js)
        self.assertIn('id="deck-rename-hint"', html)
        self.assertIn('$("deck-rename-hint").textContent = '
                      't("renameDeckHint")', js)
        self.assertIn('$("deck-rename-hint").textContent = '
                      't("newDeckHint")', js)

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
