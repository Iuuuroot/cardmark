"""v3.10.384: scheduling day-shape parity.

v3.10.125 aligned due-count day parsing, but mobile
scheduling still compared raw strings / strict ISO: SM-2
same-day freeze used last_reviewed === todayKey, FSRS
elapsed used a strict-ISO last day or 0, the same-day due
freeze checked strict ISO, and study-plan target cleaning
dropped non-YYYY-MM-DD targets.  Measured (today
2026-12-30): reps2/interval6/last "20261230" graded Good
froze on desktop but inflated to reps3/interval15 on the
phone; FSRS stability15/last "20261215" grew to 49.6 on
desktop but froze at 15 on the phone (elapsed lost);
plan target "20270110" kept on desktop, dropped on the
phone.  All four paths now parse through parseDayValue.
Differential fuzz: 800 random records x day shapes x
SM-2/FSRS, 0 differences.  Gemini flash-lite concurred.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SchedulingDayShapeTests(unittest.TestCase):
    def test_desktop_reference(self):
        rec = {"reps": 2, "interval": 6, "ease": 2.5,
               "right": 2, "wrong": 0,
               "last_reviewed": "20261230", "due": "20270105"}
        out = f.sm2_update(dict(rec), 3, date(2026, 12, 30))
        self.assertEqual((out["reps"], out["interval"]), (2, 6))
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn(
            "parseDayValue(rec.last_reviewed) === todayKey", js)
        self.assertIn("parseDayValue(rec.due)", js)
        self.assertNotIn("rec.last_reviewed === todayKey", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
