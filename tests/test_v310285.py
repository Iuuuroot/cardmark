"""v3.10.384 apkg dummy/extra/cloze."""
import pathlib, sqlite3, tempfile, time, unittest, zipfile
import flashdrill as f
def make_apkg(path, notes, extra_names=()):
    with tempfile.TemporaryDirectory() as d:
        db=pathlib.Path(d)/"collection.anki2"
        conn=sqlite3.connect(db)
        conn.execute("CREATE TABLE notes (flds TEXT, tags TEXT)")
        conn.executemany("INSERT INTO notes VALUES (?,?)",notes)
        conn.commit(); conn.close()
        with zipfile.ZipFile(path,"w") as z:
            z.write(db,"collection.anki2")
            for n in extra_names: z.writestr(n,b"zstd-bytes")
class T(unittest.TestCase):
    def test_modern_dummy_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"x.apkg"
            make_apkg(p,[("Please update\x1f", "")],["collection.anki21b"])
            cards,warnings=f.parse_apkg(p)
            self.assertEqual(cards,[])
            self.assertIn("anki21b",warnings[0])
    def test_extra_field_to_hint_and_cloze(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"x.apkg"
            make_apkg(p,[("{{c1::Paris::city}} is capital\x1fParis\x1fExtra note","geo")])
            cards,_=f.parse_apkg(p)
            self.assertEqual(cards[0].question,"[...] is capital")
            self.assertEqual(cards[0].hint,"Extra note")
    def test_cloze_flood_linear(self):
        text="{{c1::"+"x"*20
        start=time.time()
        f._anki_cloze_convert(text*2000)
        self.assertLess(time.time()-start,1.0)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
