"""v3.10.384 desktop FSRS session wiring."""
import pathlib, tempfile, unittest
import flashdrill as f
import flashdrill_app as a
ROOT=pathlib.Path(__file__).resolve().parent.parent
APP=(ROOT/"flashdrill_app.py").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_normal_session_uses_fsrs(self):
        with tempfile.TemporaryDirectory() as d:
            st=a.AppState(pathlib.Path(d)/"stats.json")
            card=f.Card("Q","A"); st.cards=[card]
            st.stats={card.id:{"right":5,"wrong":0,"reps":5,"interval":60,"ease":2.5,"fsrs_stability":60.0,"fsrs_difficulty":5.0,"last_reviewed":"2026-01-01","due":"2026-03-02"}}
            s=st.start_session(scheduler_algorithm="fsrs")
            self.assertEqual(s.scheduler_algorithm,"fsrs")
            s.revealed=True; s.grade(3)
            self.assertNotEqual(st.stats[card.id]["fsrs_stability"],60.0)
            s2=st.start_session_cards([card],scheduler_algorithm="fsrs")
            self.assertEqual(s2.scheduler_algorithm,"fsrs")
    def test_gui_and_resume_pass_settings(self):
        self.assertGreaterEqual(APP.count("scheduler_algorithm=self.scheduler_algorithm"),9)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
