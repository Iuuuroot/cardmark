"""v3.10.384: backup settings carry fsrs_scale + match bests.

Desktop export dropped fsrs_scale (optimizer result lost on
device change) and restore ignored the phone's match_best
object; phone restore ignored desktop's flat match_best_6
keys and dropped fsrs_scale when retention was absent.
Both shapes now restore on both ends.
"""
import pathlib, unittest
import flashdrill as f
import flashdrill_app as app
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BackupSettingsTests(unittest.TestCase):
    def test_clean_settings_flattens_match_best(self):
        out = app.clean_settings(
            {"match_best": {"matchBest6": 42, "junk": 1},
             "fsrs_scale": 1.8})
        self.assertEqual(out.get("match_best_6"), 42)
        self.assertNotIn("match_best", out)
        self.assertEqual(out.get("fsrs_scale"), 1.8)
    def test_mobile_accepts_flat_keys(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("match_best_(\\d+)", js)
        self.assertIn('"fsrs_scale",', 
                      (ROOT / "flashdrill_app.py").read_text(
                          encoding="utf-8"))
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
