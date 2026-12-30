"""v3.10.74: audit pass — forecast only on Statistics page."""
import datetime, unittest
import flashdrill as f
TODAY = datetime.date(2026, 12, 29)
class AuditTests(unittest.TestCase):
    def test_dashboard_has_no_forecast(self):
        self.assertNotIn("forecast",
                         f.dashboard_stats([], {}, {}, TODAY))
    def test_statistics_still_has_forecast(self):
        data = f.statistics_page_data([], {}, {}, 20, TODAY)
        self.assertEqual(len(data["forecast"]), 14)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
