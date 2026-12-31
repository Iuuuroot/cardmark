"""v3.10.384: retention/scale null healing parity.

Desktop clean_retention/clean_fsrs_scale return the
default (0.90 / 1.0) for null, empty/blank string, list
or dict.  Mobile used Number(value): Number(null)=0 and
Number("")=0 clamped retention to the 0.80 floor
(longest intervals) and scale to the 0.5 floor (intervals
halved); Number([0.9]) leaked through for scale.  Same
null-healing class as the v3.10.126 ease fix.  Mobile now
returns the default for null/blank/array before Number();
all measured shapes match desktop.  Gemini flash-lite
concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RetentionScaleHealingTests(unittest.TestCase):
    def test_desktop_reference(self):
        for v in (None, "", " ", [], {}, [0.9]):
            self.assertEqual(f.clean_retention(v), 0.9)
            self.assertEqual(f.clean_fsrs_scale(v), 1.0)
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.533: one shared fsrsNumber guard now
        # (percent spellings, boolean junk) feeds both
        # cleaners instead of two copies.
        self.assertEqual(js.count("Array.isArray(value) ||"), 1)
        self.assertIn("function fsrsNumber(value)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
