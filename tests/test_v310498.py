"""v3.10.498: keyboard navigation re-checked, arrows walk
every list and focus stays put.

Deck/folder rows, browser checkboxes, theme cards and match
tiles were Tab-only (100 checkboxes = 100 Tabs); arrows,
Home/End and Page keys walk them now.  The focus trap counted
tabindex=-1 buttons as Tab stops, so Shift+Tab at the first
reachable control escaped the sheet.  Rebuilding a list
dropped focus to <body>; the rebuilt twin row takes it back.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310498KeyboardNav(unittest.TestCase):
    def test_list_and_grid_arithmetic_exported(self):
        js = read("mobile", "app.js")
        self.assertIn("function listNavIndex(key, index, count, opts)",
                      js)
        self.assertIn(
            "function gridNavIndex(key, index, count, cols, opts)", js)
        self.assertIn("listNavIndex,", js)
        self.assertIn("gridNavIndex,", js)
        # Search results + palette gained Home/End/Page jumps.
        self.assertIn('key === "PageDown"', js)
        self.assertIn('"PageDown", "PageUp"].includes(e.key)', js)

    def test_every_list_wired(self):
        js = read("mobile", "app.js")
        for container in ("deck-list", "folder-list",
                          "folder-edit-list", "browser-list",
                          "theme-grid", "match-grid"):
            self.assertIn(
                f'listArrowKeys($("{container}")', js)
        # Moving never selects/runs: the wiring only focuses.
        block = js.split("function listArrowKeys")[1]
        block = block.split("function captureListFocus")[0]
        self.assertIn("items[next].focus();", block)
        self.assertNotIn(".click()", block)
        # Browser list hands focus back to its search box.
        self.assertIn(
            'beforeFirst: () => $("browser-search").focus()', js)
        self.assertIn(
            'onEscape: () => $("browser-search").focus()', js)

    def test_trap_counts_real_tab_stops(self):
        js = read("mobile", "app.js")
        block = js.split("function focusableIn")[1]
        block = block.split("function listArrowKeys")[0]
        self.assertIn("el.tabIndex >= 0", block)

    def test_rebuilt_lists_keep_focus(self):
        js = read("mobile", "app.js")
        self.assertIn("function captureListFocus(list)", js)
        self.assertIn("function restoreListFocus(list, saved)",
                      js)
        # Deck, folder and browser lists all capture+restore.
        self.assertGreaterEqual(
            js.count("captureListFocus(list)"), 2)
        self.assertIn('captureListFocus($("browser-list"))', js)
        self.assertGreaterEqual(
            js.count("restoreListFocus(list, savedFocus)"), 3)
        # Folder rows carry identity for an exact restore.
        self.assertIn("dataset.folderId = folder.id", js)
        self.assertIn('dataset.action = "practice"', js)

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
