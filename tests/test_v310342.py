"""v3.10.384 .apkg occlusion/image-only/empty/duplicate warnings."""
import os, sqlite3, tempfile, unittest, zipfile
import flashdrill as f
class T(unittest.TestCase):
    def test_apkg_skips_are_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "collection.anki2")
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE notes (flds TEXT, tags TEXT)")
            conn.executemany("INSERT INTO notes VALUES (?,?)", [
                ("{{c1::image-occlusion:rect:left=0.1:top=0.2}}"
                 "<img src=\"x.png\">\x1f", ""),
                ("<img src=\"cat.png\">\x1fcat", ""),
                ("apple\x1f蘋果", ""),
                ("apple\x1f蘋果2", ""),
                ("\x1forphan", ""),
            ])
            conn.commit(); conn.close()
            apkg = os.path.join(tmp, "t.apkg")
            with zipfile.ZipFile(apkg, "w") as z:
                z.write(db, "collection.anki2")
                z.writestr("media", "{}")
            cards, warnings = f.parse_apkg(apkg)
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("apple", "蘋果")])
        joined = " ".join(warnings)
        for needle in ("image-occlusion", "image-only",
                       "empty question/answer", "duplicate"):
            self.assertIn(needle, joined)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
