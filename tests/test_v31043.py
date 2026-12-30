"""v3.10.74: Anki .apkg import."""
import os
import sqlite3
import tempfile
import unittest
import zipfile

import flashdrill as f


def make_apkg(rows, media=True):
    tmp = tempfile.mkdtemp()
    db = os.path.join(tmp, "collection.anki2")
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE notes (flds TEXT, tags TEXT)")
    conn.executemany("INSERT INTO notes VALUES (?, ?)", rows)
    conn.commit(); conn.close()
    apkg = os.path.join(tmp, "deck.apkg")
    with zipfile.ZipFile(apkg, "w") as z:
        z.write(db, "collection.anki2")
        if media:
            z.writestr("media", "{}"); z.writestr("0", "img")
    return apkg


class ApkgTests(unittest.TestCase):
    def test_notes_tags_cloze_dedupe(self):
        apkg = make_apkg([
            ("apple\x1f蘋果", "fruit food"),
            ("Capital is {{c1::Taipei}}\x1f", "geo"),
            ("apple\x1f重複", ""),
            ("\x1fempty q", ""),
        ])
        cards, warnings = f.parse_apkg(apkg)
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0].tags, ["fruit", "food"])
        self.assertIn("[...]", cards[1].question)
        self.assertTrue(cards[1].cloze)
        self.assertTrue(any("media" in w for w in warnings))

    def test_bad_file(self):
        cards, warnings = f.parse_apkg("/nonexistent/x.apkg")
        self.assertEqual(cards, [])
        self.assertTrue(warnings)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
