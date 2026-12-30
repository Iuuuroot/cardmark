"""v3.10.494: command palette re-checked, every More
action is findable and the open palette stays current.

The three file-picker rows (import .md, import CSV/Anki,
import backup) were the only non-destructive More actions
missing from quick search, so searching import/restore
never found them.  An open palette also kept the catalog
it was built with: another tab renaming/deleting decks
left deck rows pointing at stale indexes, and a remote
assessment lock left it runnable.  A second Enter/click
during the exit fade ran the row twice (toggles flipped
back), held Enter reopened the palette through the
opener button, and reopening within the exit fade closed
the closing sheet and showed nothing.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310494Palette(unittest.TestCase):
    def test_import_rows_in_catalog(self):
        js = read("mobile", "app.js")
        catalog = js.split("function paletteCatalog()")[1]
        catalog = catalog.split("function syncPaletteSelection")[0]
        for row, target in (
                ('["import-md", t("import")', '"import-file"'),
                ('["import-csv", t("importCsv")',
                 '"import-csv-file"'),
                ('["backup-import", t("backupImport")',
                 '"backup-file"')):
            self.assertIn(row, catalog)
            self.assertIn(f'$({target}).click()', catalog)
        # Both languages find them.
        self.assertIn("restore 匯入備份 還原備份", catalog)
        self.assertIn("import csv tsv anki apkg 匯入", catalog)

    def test_open_palette_stays_current(self):
        js = read("mobile", "app.js")
        # Cross-tab sync rebuilds the open catalog, like the
        # deck sheet re-renders (stale deck indexes).
        self.assertIn("function refreshPaletteCatalog()", js)
        sync = js.split('window.addEventListener("storage"')[1]
        self.assertIn("refreshPaletteCatalog();", sync)
        # A lock arriving while open closes quick search,
        # and running a row re-checks the lock.
        lock = js.split("function refreshExamLock()")[1]
        lock = lock.split("const I18N_NODES")[0]
        self.assertIn('hideSheet("palette-sheet")', lock)
        run = js.split("function runPaletteItem(i)")[1]
        run = run.split('$("palette-input")')[0]
        self.assertIn("assessmentBlocked()", run)
        self.assertIn('classList.contains("closing")', run)

    def test_no_double_run_or_dead_reopen(self):
        js = read("mobile", "app.js")
        keys = js.split(
            '$("palette-input").addEventListener("keydown"')[1]
        keys = keys.split('$("palette-open")')[0]
        self.assertIn("if (e.repeat) return;", keys)
        # Reopening during the exit fade reopens instead of
        # "closing" the closing sheet (both entry points).
        self.assertGreaterEqual(
            js.count('!$("palette-sheet").classList'
                     '.contains("closing")'), 3)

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
