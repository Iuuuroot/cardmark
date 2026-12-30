"""v3.10.402: folder management in plain words.

Blank folder names silently became 資料夾/Folders and
duplicate names were allowed on both platforms (same-named
folders look identical and backup-merge folds them into
one).  Desktop also deleted a folder on one tap with no
confirmation, its edit list only showed the first 14 decks
(members beyond that could never be removed, the rest
invisible unexplained), and picking past the deck cap was
silently truncated on save.  All fixed, mobile + desktop.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310402Folders(unittest.TestCase):
    def test_folder_name_problem(self):
        folders, folder = f.create_folder([], "英文")
        self.assertIsNone(f.folder_name_problem(folders, "數學"))
        self.assertEqual(
            f.folder_name_problem(folders, "  "), "blank")
        self.assertEqual(
            f.folder_name_problem(folders, "英文"), "duplicate")
        self.assertEqual(
            f.folder_name_problem(folders, " ENGLISH ".replace(
                "ENGLISH", "英文")), "duplicate")
        # Renaming itself is fine; case-insensitive duplicate.
        self.assertIsNone(f.folder_name_problem(
            folders, "英文", exclude_id=folder["id"]))
        folders, _ = f.create_folder(folders, "Math")
        self.assertEqual(
            f.folder_name_problem(folders, "math"), "duplicate")

    def test_mobile_wiring_and_words(self):
        js = read("mobile", "app.js")
        self.assertIn("function folderNameProblem(", js)
        self.assertIn("folderNameProblem(state.folders, name)", js)
        self.assertIn("folderNameProblem(\n        state.folders, typedName, editingFolderId)", js)
        for needle in ("先幫資料夾取個名字",
                       "已有同名資料夾，換一個名稱",
                       "Give the folder a name first",
                       "A folder with that name exists"):
            self.assertIn(needle, js)
        # Blank no longer defaults to a folder called 資料夾.
        self.assertNotIn(
            '$("folder-name").value.trim() || t("folders")', js)

    def test_desktop_confirm_members_first_and_cap(self):
        app = read("flashdrill_app.py")
        self.assertIn("folder_name_problem", app)
        self.assertIn('"folder_delete_confirm"', app)
        self.assertIn("self._confirm_sheet(\n                    self._t(\"folder_delete\")", app)
        self.assertIn("folder_decks_more", app)
        self.assertIn("ordered[:60]", app)
        self.assertNotIn("zip(paths[:14], entries[:14])", app)
        self.assertIn("folder_deck_limit", app)
        for needle in ("先幫資料夾取個名字",
                       "已有同名資料夾，換一個名稱",
                       "裡面 {n} 副牌組只是不再歸在一起，"
                       "牌組與學習進度會保留",
                       "還有 {n} 副牌組沒顯示"):
            self.assertIn(needle, app)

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
