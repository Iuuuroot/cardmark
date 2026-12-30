"""v3.10.409: import (Anki/CSV/Markdown) plain-word errors."""
import os
import pathlib
import sqlite3
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
README = (ROOT / "README.md").read_text()


def make_apkg(rows):
    tmp = tempfile.mkdtemp()
    db = os.path.join(tmp, "collection.anki2")
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE notes (flds TEXT, tags TEXT)")
    conn.executemany("INSERT INTO notes VALUES (?, ?)", rows)
    conn.commit(); conn.close()
    apkg = os.path.join(tmp, "deck.apkg")
    with zipfile.ZipFile(apkg, "w") as z:
        z.write(db, "collection.anki2")
    return pathlib.Path(apkg)


class DesktopApkgImport(unittest.TestCase):
    def test_preview_and_import_file_use_apkg_parser(self):
        # GUI wiring: preview + direct import both route
        # .apkg to the core parser, dialog offers the type.
        self.assertIn("_parse_apkg_dedup", APP)
        self.assertEqual(APP.count('suffix.lower() == ".apkg"'), 2)
        self.assertIn("*.csv *.tsv *.txt *.apkg", APP)
        self.assertIn('"import_csv": "匯入 CSV／Anki"', APP)
        self.assertIn('"import_csv": "Import CSV / Anki"', APP)

    def test_apkg_preview_dedups_against_loaded(self):
        import flashdrill_app as app
        state = app.AppState.__new__(app.AppState)
        import flashdrill
        state.cards = [flashdrill.Card(question="apple",
                                       answer="蘋果")]
        apkg = make_apkg([("apple\x1f蘋果", ""),
                          ("banana\x1f香蕉", "fruit")])
        preview = state.preview_import_file(apkg)
        self.assertEqual(preview["total"], 1)
        self.assertEqual(preview["cards"][0].question, "banana")
        self.assertTrue(any("already in your decks" in w
                            for w in preview["warnings"]))


class MobileImportGuidance(unittest.TestCase):
    def test_binary_files_named_with_next_step(self):
        self.assertIn("function importUnsupportedKind", JS)
        self.assertIn("手機還不能直接匯入 .apkg", JS)
        self.assertIn("先另存為 CSV", JS)
        self.assertIn("cannot import .apkg directly", JS)
        self.assertIn("save it as CSV first", JS)
        # both handlers consult it before reading as text
        # (definition + md + csv single + csv multi, v493)
        self.assertEqual(JS.count("importUnsupportedKind("), 4)
        self.assertIn('importCsv: "匯入 CSV／Anki"', JS)
        self.assertIn('data-i18n="importCsv">匯入 CSV／Anki<', HTML)

    def test_empty_imports_show_example(self):
        self.assertIn("apple,蘋果", JS)
        self.assertIn("Q: 題目", JS)
        self.assertIn("匯入 CSV/TSV/Anki", README)
        self.assertIn("桌面版也能直接匯入 Anki `.apkg`", README)


if __name__ == "__main__":
    unittest.main()
