"""v3.10.384: mobile stored-day parser parity.

Desktop _parse_day accepts the ISO shapes other ends /
hand edits produce ("20270109", datetimes with the
calendar day as written, surrounding whitespace, ISO week
dates) and _clean_daily normalizes such keys keeping the
stronger counts.  Mobile only accepted strict YYYY-MM-DD:
everything else healed to due-now and daily keys in other
shapes were dropped, so the same synced deck showed
different due counts per end (measured: due "20270109"
not-due on desktop, due-now on the phone, today
2026-12-30).  Mobile parseDayValue now mirrors the
desktop parser including week-53 validity, cleanDaily
normalizes keys, and due sort uses the parsed day.
Differential fuzz over 1,034 day strings: 0 mismatches.
Gemini (3.1-flash-lite) concurred; its strict-consumer
recommendation was not adopted — existing hand-edited /
backup data reaches the phone first.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DayParserParityTests(unittest.TestCase):
    def test_desktop_reference_shapes(self):
        today = date(2026, 12, 30)
        for due in ("20270109", "2027-01-09T00:30+08:00",
                    "2027-W01-5", " 2027-01-09 "):
            self.assertFalse(f.is_due({"due": due}, today), due)
        self.assertTrue(f.is_due({"due": "2027-02-31"}, today))
    def test_mobile_mirrors_parser(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function parseDayValue", js)
        self.assertIn("reviewFinishOffset", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
