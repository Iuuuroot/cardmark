"""v3.10.384 cloze import: Back Extra substring, mixed occ."""
import os, sqlite3, tempfile, unittest, zipfile
import flashdrill as f
class T(unittest.TestCase):
    def test_back_extra_in_question_not_answer(self):
        cards, _ = f.parse_import_text(
            "#columns:Text\tBack Extra\n"
            "Paris is in {{c1::France}}\tParis\n", "tsv")
        self.assertEqual([(c.question, c.answer, c.hint)
                          for c in cards],
                         [("Paris is in [...]", "France", "")])
    def test_mixed_occ_and_cloze(self):
        for extra, hint in (("", ""), ("note", "note")):
            cards, warnings = f.parse_import_text(
                "#columns:Text\tBack Extra\n"
                "![x](x.png) {{occ:10,10,20,20}} capital "
                "{{c1::Paris}}\t" + extra + "\n", "tsv")
            self.assertEqual(len(cards), 1, warnings)
            self.assertIn("{{occ:10,10,20,20}}",
                          cards[0].question)
            self.assertIn("[...]", cards[0].question)
            self.assertEqual(cards[0].answer, "Paris")
            self.assertEqual(cards[0].hint, hint)
            self.assertTrue(cards[0].cloze)
    def test_apkg_mixed_occ_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "collection.anki2")
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE notes (flds TEXT, tags TEXT)")
            conn.execute("INSERT INTO notes VALUES (?,?)", (
                "![x](x.png) {{occ:10,10,20,20}} capital "
                "{{c1::Paris}}\x1fnote", ""))
            conn.commit(); conn.close()
            apkg = os.path.join(tmp, "t.apkg")
            with zipfile.ZipFile(apkg, "w") as z:
                z.write(db, "collection.anki2")
            cards, _ = f.parse_apkg(apkg)
        self.assertEqual(len(cards), 1)
        self.assertIn("{{occ:10,10,20,20}}", cards[0].question)
        self.assertEqual(cards[0].answer, "Paris")
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
