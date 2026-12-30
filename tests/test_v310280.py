"""v3.10.384 edit-card progress migration."""
import pathlib, tempfile, unittest
import flashdrill as f
import flashdrill_app as a
class T(unittest.TestCase):
    def test_cloze_edit_keeps_progress(self):
        with tempfile.TemporaryDirectory() as d:
            deck=pathlib.Path(d)/"deck.md"
            deck.write_text("Q: Capital?\nA: Paris\n\nQ: Other\nA: X\n",encoding="utf-8")
            st=a.AppState(pathlib.Path(d)/"s.json"); st.load_paths([deck])
            card=st.cards[0]
            st.stats[card.id]={"right":9,"wrong":0,"reps":4,"interval":30,"ease":2.5,"favorite":True,"suspended":True}
            st.save_stats()
            out=st.edit_card(card,"{{Paris}} is the capital","Paris")
            self.assertEqual(out.question,"[...] is the capital")
            rec=st.stats.get(out.id)
            self.assertIsNotNone(rec)
            self.assertEqual(rec["right"],9)
            self.assertTrue(rec["suspended"])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
